"""Ordered `Dict`/`Set` models (Mojo iterates in insertion order; vstd's hash tables have no order).

Each is a vstd hash table plus a `Vec` of keys in insertion order, related by `wf()`; every operation is
verified. One copy is emitted per key type a program uses (keys are integers or Bool).
"""

DICT_TEMPLATE = r"""
/// Mojo `Dict[Int, V]`: a hash map plus the insertion order Mojo iterates in.
#[verifier::reject_recursive_types(V)]
pub struct MDict_{K}<V> {
    pub m: HashMapWithView<{K}, V>,
    pub order: Vec<{K}>,
}

impl<V> View for MDict_{K}<V> {
    type V = Map<{K}, V>;
    open spec fn view(&self) -> Map<{K}, V> { self.m@ }
}

impl<V> MDict_{K}<V> {
    /// The order lists each key exactly once.
    pub open spec fn wf(&self) -> bool {
        self.order@.no_duplicates() && (forall|k: {K}| #![auto] self.order@.contains(k) <==> self.m@.contains_key(k))
    }

    /// Keys in iteration (insertion) order.
    pub open spec fn keys(&self) -> Seq<{K}> { self.order@ }

    pub fn new() -> (r: Self)
        ensures r@ == Map::<{K}, V>::empty(), r.keys() == Seq::<{K}>::empty(), r.wf(),
    {
        MDict_{K} { m: HashMapWithView::new(), order: Vec::new() }
    }

    pub fn len(&self) -> (r: usize)
        ensures r == self@.len(),
    {
        self.m.len()
    }

    pub fn contains_key(&self, k: &{K}) -> (r: bool)
        ensures r == self@.contains_key(*k),
    {
        self.m.contains_key(k)
    }

    pub fn get(&self, k: &{K}) -> (r: Option<&V>)
        ensures
            match r { Some(v) => self@.contains_key(*k) && *v == self@[*k], None => !self@.contains_key(*k) },
    {
        self.m.get(k)
    }

    /// `d[k] = v`: a new key goes last; an existing key keeps its position.
    pub fn insert(&mut self, k: {K}, v: V)
        requires old(self).wf(),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.insert(k, v),
            final(self).keys() == if old(self)@.contains_key(k) { old(self).keys() } else { old(self).keys().push(k) },
    {
        let ghost o0 = self.order@;
        let ghost om = self.m@;
        let present = self.m.contains_key(&k);
        if !present {
            self.order.push(k);
            proof { lemma_push_fresh(o0, k); }
        }
        self.m.insert(k, v);
        proof {
            assert forall|x: {K}| #![auto] self.order@.contains(x) <==> self.m@.contains_key(x) by {
                assert(o0.contains(x) <==> om.contains_key(x));
                assert(self.m@.contains_key(x) <==> (om.contains_key(x) || x == k));
            };
        }
    }

    pub fn key_count(&self) -> (r: usize)
        ensures r == self.keys().len(),
    {
        self.order.len()
    }

    pub fn key_at(&self, i: usize) -> (r: {K})
        requires self.wf(), i < self.keys().len(),
        ensures r == self.keys()[i as int], self@.contains_key(r),
    {
        proof { assert(self.order@.contains(self.order@[i as int])); }
        self.order[i]
    }

    /// `d.pop(k)` (the caller checks presence: Mojo raises KeyError otherwise)
    pub fn pop(&mut self, k: &{K}) -> (r: V)
        requires old(self).wf(), old(self)@.contains_key(*k),
        ensures
            final(self).wf(),
            r == old(self)@[*k], final(self)@ == old(self)@.remove(*k),
            final(self).keys() == old(self).keys().filter(|x: {K}| x != *k),
    {
        let key = *k;
        let mut kept: Vec<{K}> = Vec::new();
        let n = self.order.len();
        let mut j: usize = 0;
        while j < n
            invariant
                j <= n, n == self.order@.len(), self.order@.no_duplicates(),
                kept@ == self.order@.subrange(0, j as int).filter(|x: {K}| x != key),
                kept@.no_duplicates(),
                forall|x: {K}| #![auto] kept@.contains(x) <==> (self.order@.subrange(0, j as int).contains(x) && x != key),
            decreases n - j,
        {
            let x = self.order[j];
            proof {
                let s = self.order@.subrange(0, j as int + 1);
                assert(s.drop_last() =~= self.order@.subrange(0, j as int));
                reveal_with_fuel(Seq::filter, 1);
                assert(!self.order@.subrange(0, j as int).contains(x)) by {
                    if self.order@.subrange(0, j as int).contains(x) {
                        let q = choose|q: int| 0 <= q < j && self.order@.subrange(0, j as int)[q] == x;
                        assert(self.order@[q] == self.order@[j as int]);
                    }
                };
                lemma_subrange_push(self.order@, j as int);
            }
            let ghost before = kept@;
            if x != key {
                kept.push(x);
                proof { lemma_push_fresh(before, x); }
            }
            proof {
                let s = self.order@.subrange(0, j as int + 1);
                assert forall|y: {K}| #![auto] kept@.contains(y) <==> (s.contains(y) && y != key) by {
                    assert(s.contains(y) <==> (self.order@.subrange(0, j as int).contains(y) || y == self.order@[j as int]));
                    assert(before.contains(y) <==> (self.order@.subrange(0, j as int).contains(y) && y != key));
                    if x != key {
                        assert(kept@.contains(y) <==> (before.contains(y) || y == x));
                    } else {
                        assert(kept@ == before);
                    }
                };
            }
            j = j + 1;
        }
        proof { assert(self.order@.subrange(0, n as int) =~= self.order@); }
        let r = self.m.remove(k);
        self.order = kept;
        match r { Some(v) => v, None => unreached() }
    }
}


impl<V: Copy> MDict_{K}<V> {
    /// `d.copy()` of a Dict of copyable values: the same entries, in the same order
    pub fn copy(&self) -> (r: Self)
        requires self.wf(),
        ensures r.wf(), r@ == self@, r.keys() == self.keys(),
    {
        let mut r = Self::new();
        let n = self.order.len();
        let mut j: usize = 0;
        while j < n
            invariant
                j <= n, n == self.order@.len(), self.wf(), r.wf(),
                r.keys() == self.order@.subrange(0, j as int),
                forall|x: {K}| #![auto] r@.contains_key(x) <==> self.order@.subrange(0, j as int).contains(x),
                forall|x: {K}| #![auto] r@.contains_key(x) ==> r@[x] == self@[x],
            decreases n - j,
        {
            let x = self.order[j];
            proof {
                assert(!self.order@.subrange(0, j as int).contains(x)) by {
                    if self.order@.subrange(0, j as int).contains(x) {
                        let q = choose|q: int| 0 <= q < j && self.order@.subrange(0, j as int)[q] == x;
                        assert(self.order@[q] == self.order@[j as int]);
                    }
                };
                lemma_subrange_push(self.order@, j as int);
                assert(self.order@.subrange(0, j as int + 1) =~= self.order@.subrange(0, j as int).push(x));
                assert(self.order@.contains(x));
            }
            let v = match self.m.get(&x) { Some(v) => *v, None => { proof { assert(false); } unreached() } };
            r.insert(x, v);
            j = j + 1;
        }
        proof {
            assert(self.order@.subrange(0, n as int) =~= self.order@);
            assert(r@ =~= self@);
        }
        r
    }
}
"""

SET_TEMPLATE = r"""
/// Mojo `Set[Int]`: a hash set plus the insertion order Mojo iterates in.
pub struct MSet_{K} {
    pub s: HashSetWithView<{K}>,
    pub order: Vec<{K}>,
}

impl View for MSet_{K} {
    type V = Set<{K}>;
    open spec fn view(&self) -> Set<{K}> { self.s@ }
}

impl MSet_{K} {
    pub open spec fn wf(&self) -> bool {
        self.order@.no_duplicates() && (forall|k: {K}| #![auto] self.order@.contains(k) <==> self.s@.contains(k))
    }

    pub open spec fn keys(&self) -> Seq<{K}> { self.order@ }

    pub fn new() -> (r: Self)
        ensures r@ == Set::<{K}>::empty(), r.keys() == Seq::<{K}>::empty(), r.wf(),
    {
        MSet_{K} { s: HashSetWithView::new(), order: Vec::new() }
    }

    pub fn len(&self) -> (r: usize)
        ensures r == self@.len(),
    {
        self.s.len()
    }

    pub fn contains(&self, k: &{K}) -> (r: bool)
        ensures r == self@.contains(*k),
    {
        self.s.contains(k)
    }

    /// `s.add(k)`: a new element goes last; re-adding keeps its position.
    pub fn insert(&mut self, k: {K})
        requires old(self).wf(),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.insert(k),
            final(self).keys() == if old(self)@.contains(k) { old(self).keys() } else { old(self).keys().push(k) },
    {
        let ghost o0 = self.order@;
        let ghost os = self.s@;
        let present = self.s.contains(&k);
        if !present {
            self.order.push(k);
            proof { lemma_push_fresh(o0, k); }
        }
        let _ = self.s.insert(k);
        proof {
            assert forall|x: {K}| #![auto] self.order@.contains(x) <==> self.s@.contains(x) by {
                assert(o0.contains(x) <==> os.contains(x));
                assert(self.s@.contains(x) <==> (os.contains(x) || x == k));
            };
        }
    }

    /// `s.copy()`: the same elements, in the same order (each re-inserted in order)
    pub fn copy(&self) -> (r: Self)
        requires self.wf(),
        ensures r.wf(), r@ == self@, r.keys() == self.keys(),
    {
        let mut r = Self::new();
        let n = self.order.len();
        let mut j: usize = 0;
        while j < n
            invariant
                j <= n, n == self.order@.len(), self.wf(), r.wf(),
                r.keys() == self.order@.subrange(0, j as int),
                forall|x: {K}| #![auto] r@.contains(x) <==> self.order@.subrange(0, j as int).contains(x),
            decreases n - j,
        {
            let x = self.order[j];
            proof {
                assert(!self.order@.subrange(0, j as int).contains(x)) by {
                    if self.order@.subrange(0, j as int).contains(x) {
                        let q = choose|q: int| 0 <= q < j && self.order@.subrange(0, j as int)[q] == x;
                        assert(self.order@[q] == self.order@[j as int]);
                    }
                };
                lemma_subrange_push(self.order@, j as int);
                assert(self.order@.subrange(0, j as int + 1) =~= self.order@.subrange(0, j as int).push(x));
            }
            r.insert(x);
            j = j + 1;
        }
        proof {
            assert(self.order@.subrange(0, n as int) =~= self.order@);
            assert(r@ =~= self@);
        }
        r
    }

    pub fn key_count(&self) -> (r: usize)
        ensures r == self.keys().len(),
    {
        self.order.len()
    }

    pub fn key_at(&self, i: usize) -> (r: {K})
        requires self.wf(), i < self.keys().len(),
        ensures r == self.keys()[i as int], self@.contains(r),
    {
        proof { assert(self.order@.contains(self.order@[i as int])); }
        self.order[i]
    }

    /// `s.remove(k)` (the caller checks presence: Mojo raises KeyError otherwise)
    pub fn remove(&mut self, k: &{K})
        requires old(self).wf(), old(self)@.contains(*k),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.remove(*k),
            final(self).keys() == old(self).keys().filter(|x: {K}| x != *k),
    {
        let key = *k;
        let mut kept: Vec<{K}> = Vec::new();
        let n = self.order.len();
        let mut j: usize = 0;
        while j < n
            invariant
                j <= n, n == self.order@.len(), self.order@.no_duplicates(),
                kept@ == self.order@.subrange(0, j as int).filter(|x: {K}| x != key),
                kept@.no_duplicates(),
                forall|x: {K}| #![auto] kept@.contains(x) <==> (self.order@.subrange(0, j as int).contains(x) && x != key),
            decreases n - j,
        {
            let x = self.order[j];
            proof {
                let s = self.order@.subrange(0, j as int + 1);
                assert(s.drop_last() =~= self.order@.subrange(0, j as int));
                reveal_with_fuel(Seq::filter, 1);
                assert(!self.order@.subrange(0, j as int).contains(x)) by {
                    if self.order@.subrange(0, j as int).contains(x) {
                        let q = choose|q: int| 0 <= q < j && self.order@.subrange(0, j as int)[q] == x;
                        assert(self.order@[q] == self.order@[j as int]);
                    }
                };
                lemma_subrange_push(self.order@, j as int);
            }
            let ghost before = kept@;
            if x != key {
                kept.push(x);
                proof { lemma_push_fresh(before, x); }
            }
            proof {
                let s = self.order@.subrange(0, j as int + 1);
                assert forall|y: {K}| #![auto] kept@.contains(y) <==> (s.contains(y) && y != key) by {
                    assert(s.contains(y) <==> (self.order@.subrange(0, j as int).contains(y) || y == self.order@[j as int]));
                    assert(before.contains(y) <==> (self.order@.subrange(0, j as int).contains(y) && y != key));
                    if x != key {
                        assert(kept@.contains(y) <==> (before.contains(y) || y == x));
                    } else {
                        assert(kept@ == before);
                    }
                };
            }
            j = j + 1;
        }
        proof { assert(self.order@.subrange(0, n as int) =~= self.order@); }
        let _ = self.s.remove(k);
        self.order = kept;
    }
}

"""


def dict_impl(key_rust: str) -> str:
    return DICT_TEMPLATE.replace("{K}", key_rust)


def set_impl(key_rust: str) -> str:
    return SET_TEMPLATE.replace("{K}", key_rust)
