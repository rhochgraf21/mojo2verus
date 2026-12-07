"""Phase 5a String methods for the prelude (verified Verus; exact Mojo 1.2 semantics, docs/semantics-facts.md)."""

STRINGS2 = r"""

// ---------------------------------------------------------------- Phase 5a: more String methods
// Exact Mojo 1.2 semantics (docs/semantics-facts.md, Phase 5). Whitespace for strip()/split() is the ASCII set
// \t \n \v \f \r, space and \x1c-\x1e (observed: NBSP, NEL and \x1f are not whitespace).

pub open spec fn is_ws(b: u8) -> bool { b == 32 || (9 <= b && b <= 13) || (28 <= b && b <= 30) }

pub fn is_ws_exec(b: u8) -> (r: bool)
    ensures r == is_ws(b),
{
    b == 32 || (9 <= b && b <= 13) || (28 <= b && b <= 30)
}

/// First non-whitespace position at or after `i` (or the end).
pub open spec fn lws(s: Seq<u8>, i: int) -> int
    decreases s.len() - i
{
    if i >= s.len() { s.len() as int } else if is_ws(s[i]) { lws(s, i + 1) } else { i }
}

/// One past the last non-whitespace position before `j` (or 0).
pub open spec fn rws(s: Seq<u8>, j: int) -> int
    decreases j
{
    if j <= 0 { 0 } else if is_ws(s[j - 1]) { rws(s, j - 1) } else { j }
}

pub proof fn lemma_lws(s: Seq<u8>, i: int)
    requires 0 <= i <= s.len(),
    ensures i <= lws(s, i) <= s.len(), lws(s, i) < s.len() ==> !is_ws(s[lws(s, i)]),
    decreases s.len() - i
{
    if i < s.len() && is_ws(s[i]) { lemma_lws(s, i + 1); }
}

pub proof fn lemma_rws(s: Seq<u8>, j: int)
    requires 0 <= j <= s.len(),
    ensures 0 <= rws(s, j) <= j, rws(s, j) > 0 ==> !is_ws(s[rws(s, j) - 1]),
    decreases j
{
    if j > 0 && is_ws(s[j - 1]) { lemma_rws(s, j - 1); }
}

/// If some non-whitespace byte lies in [i, j), the trimmed range is non-empty and in order.
pub proof fn lemma_lws_rws(s: Seq<u8>, i: int, j: int)
    requires 0 <= i <= j <= s.len(),
    ensures lws(s, i) < j ==> lws(s, i) < rws(s, j),
    decreases j - i
{
    lemma_lws(s, i);
    lemma_rws(s, j);
    if j > i && is_ws(s[j - 1]) {
        lemma_lws_rws(s, i, j - 1);
        if lws(s, i) < j && lws(s, i) == j - 1 {
            // s[j-1] is whitespace, so lws(s, i) cannot stop there
        }
    }
}

/// A copy of bytes [a, b).
pub fn bytes_sub(s: &MString, a: usize, b: usize) -> (r: MString)
    requires a <= b <= s@.len(),
    ensures r@ == s@.subrange(a as int, b as int),
{
    let mut r: Vec<u8> = Vec::new();
    let mut i: usize = a;
    while i < b
        invariant a <= i <= b, b <= s@.len(), r@ == s@.subrange(a as int, i as int),
        decreases b - i,
    {
        r.push(s.bytes[i]);
        proof { assert(s@.subrange(a as int, i as int + 1) =~= s@.subrange(a as int, i as int).push(s@[i as int])); }
        i = i + 1;
    }
    MString::from_bytes(r)
}

pub open spec fn mojo_lstrip(s: Seq<u8>) -> Seq<u8> { s.subrange(lws(s, 0), s.len() as int) }
pub open spec fn mojo_rstrip(s: Seq<u8>) -> Seq<u8> { s.subrange(0, rws(s, s.len() as int)) }
pub open spec fn mojo_strip(s: Seq<u8>) -> Seq<u8> {
    if rws(s, s.len() as int) <= lws(s, 0) { Seq::empty() } else { s.subrange(lws(s, 0), rws(s, s.len() as int)) }
}

fn lws_exec(s: &MString, i0: usize) -> (r: usize)
    requires i0 <= s@.len(),
    ensures r as int == lws(s@, i0 as int),
{
    let mut i = i0;
    while i < s.bytes.len() && is_ws_exec(s.bytes[i])
        invariant i0 <= i <= s@.len(), lws(s@, i0 as int) == lws(s@, i as int),
        decreases s.bytes.len() - i,
    {
        i = i + 1;
    }
    i
}

fn rws_exec(s: &MString, j0: usize) -> (r: usize)
    requires j0 <= s@.len(),
    ensures r as int == rws(s@, j0 as int),
{
    let mut j = j0;
    while j > 0 && is_ws_exec(s.bytes[j - 1])
        invariant j <= j0 <= s@.len(), rws(s@, j0 as int) == rws(s@, j as int),
        decreases j,
    {
        j = j - 1;
    }
    j
}

pub fn mstr_lstrip(s: &MString) -> (r: MString)
    ensures r@ == mojo_lstrip(s@),
{
    let a = lws_exec(s, 0);
    proof { lemma_lws(s@, 0); }
    bytes_sub(s, a, s.bytes.len())
}

pub fn mstr_rstrip(s: &MString) -> (r: MString)
    ensures r@ == mojo_rstrip(s@),
{
    let b = rws_exec(s, s.bytes.len());
    proof { lemma_rws(s@, s@.len() as int); }
    bytes_sub(s, 0, b)
}

pub fn mstr_strip(s: &MString) -> (r: MString)
    ensures r@ == mojo_strip(s@),
{
    let a = lws_exec(s, 0);
    let b = rws_exec(s, s.bytes.len());
    proof { lemma_lws(s@, 0); lemma_rws(s@, s@.len() as int); }
    if b <= a {
        return MString::empty();
    }
    bytes_sub(s, a, b)
}

// ---- count / replace / rfind (non-overlapping, left to right)

pub open spec fn count_from(a: Seq<u8>, t: Seq<u8>, i: int) -> int
    decreases a.len() - i when t.len() > 0
{
    if i + t.len() > a.len() { 0 }
    else if is_match(a, t, i) { 1 + count_from(a, t, i + t.len()) }
    else { count_from(a, t, i + 1) }
}

/// Mojo `count(t)`: non-overlapping occurrences; an empty `t` gives len + 1 (observed).
pub open spec fn mojo_count(a: Seq<u8>, t: Seq<u8>) -> int {
    if t.len() == 0 { a.len() as int + 1 } else { count_from(a, t, 0) }
}

pub proof fn lemma_count_from_bound(a: Seq<u8>, t: Seq<u8>, i: int)
    requires t.len() > 0, 0 <= i,
    ensures 0 <= count_from(a, t, i) <= if i <= a.len() { a.len() - i + 1 } else { 1 },
    decreases a.len() - i
{
    if i + t.len() > a.len() {
    } else if is_match(a, t, i) {
        lemma_count_from_bound(a, t, i + t.len());
    } else {
        lemma_count_from_bound(a, t, i + 1);
    }
}

pub fn mstr_count(a: &MString, t: &MString) -> (r: i64)
    requires t@.len() > 0 || a@.len() < i64::MAX,  // Mojo computes len + 1 in Int for an empty pattern
    ensures r as int == mojo_count(a@, t@),
{
    let n = a.byte_length();
    if t.bytes.len() == 0 {
        return n + 1;
    }
    let mut c: i64 = 0;
    let mut i: usize = 0;
    while t.bytes.len() <= a.bytes.len() - i
        invariant
            t@.len() > 0, n as int == a@.len(), 0 <= c, c as int <= i,
            i <= a@.len(),
            mojo_count(a@, t@) == c + count_from(a@, t@, i as int),
        decreases a.bytes.len() - i,
    {
        if mstr_matches_at(a, t, i) {
            c = c + 1;
            i = i + t.bytes.len();
        } else {
            i = i + 1;
        }
    }
    c
}

pub open spec fn replace_from(a: Seq<u8>, t: Seq<u8>, u: Seq<u8>, i: int) -> Seq<u8>
    decreases a.len() - i when t.len() > 0
{
    if i >= a.len() { Seq::empty() }
    else if i + t.len() <= a.len() && is_match(a, t, i) { u + replace_from(a, t, u, i + t.len()) }
    else { seq![a[i]] + replace_from(a, t, u, i + 1) }
}

/// Mojo `replace(t, u)` for a non-empty `t` (non-overlapping, left to right).
pub open spec fn mojo_replace(a: Seq<u8>, t: Seq<u8>, u: Seq<u8>) -> Seq<u8> { replace_from(a, t, u, 0) }

pub fn mstr_replace(a: &MString, t: &MString, u: &MString) -> (r: MString)
    requires t@.len() > 0,  // Mojo's empty-pattern replace (inserts before each character) is not modeled
    ensures r@ == mojo_replace(a@, t@, u@),
{
    let mut r = MString::empty();
    let mut i: usize = 0;
    while i < a.bytes.len()
        invariant
            t@.len() > 0, i <= a@.len(),
            mojo_replace(a@, t@, u@) == r@ + replace_from(a@, t@, u@, i as int),
        decreases a.bytes.len() - i,
    {
        let ghost r0 = r@;
        if t.bytes.len() <= a.bytes.len() - i && mstr_matches_at(a, t, i) {
            mstr_append(&mut r, u);
            proof {
                assert(r0 + (u@ + replace_from(a@, t@, u@, i + t@.len())) =~= (r0 + u@) + replace_from(a@, t@, u@, i + t@.len()));
            }
            i = i + t.bytes.len();
        } else {
            r.bytes.push(a.bytes[i]);
            proof {
                assert(r0 + (seq![a@[i as int]] + replace_from(a@, t@, u@, i + 1)) =~= r0.push(a@[i as int]) + replace_from(a@, t@, u@, i + 1));
            }
            i = i + 1;
        }
    }
    proof { assert(r@ + Seq::<u8>::empty() =~= r@); }
    r
}

/// Last match at a position in [lo, j], or -1.
pub open spec fn rlast(a: Seq<u8>, t: Seq<u8>, j: int, lo: int) -> int
    decreases j - lo + 1
{
    if j < lo { -1 } else if is_match(a, t, j) { j } else { rlast(a, t, j - 1, lo) }
}

/// Mojo `rfind(t, start)` for a non-empty `t`: the last occurrence at or after `start` (a negative start
/// counts from the end, clamped at 0; observed).
pub open spec fn mojo_rfind(a: Seq<u8>, t: Seq<u8>, start: int) -> int {
    let lo = if start >= 0 { start } else if start + a.len() >= 0 { start + a.len() } else { 0 };
    rlast(a, t, a.len() - t.len(), lo)
}

pub fn mstr_rfind(a: &MString, t: &MString, start: i64) -> (r: i64)
    requires t@.len() > 0,
    ensures r as int == mojo_rfind(a@, t@, start as int),
{
    let n = a.byte_length();
    let lo: i64 = if start >= 0 { start } else if start + n >= 0 { start + n } else { 0 };
    if t.bytes.len() > a.bytes.len() {
        return -1;
    }
    let mut j: usize = a.bytes.len() - t.bytes.len();
    loop
        invariant
            t@.len() > 0, n as int == a@.len(), 0 <= lo, j + t@.len() <= a@.len(),
            mojo_rfind(a@, t@, start as int) == rlast(a@, t@, j as int, lo as int),
        decreases j,
    {
        if (j as i64) < lo {
            return -1;
        }
        if mstr_matches_at(a, t, j) {
            return j as i64;
        }
        if j == 0 {
            proof { assert(rlast(a@, t@, -1, lo as int) == -1); }
            return -1;
        }
        j = j - 1;
    }
}

// ---- split / join

pub open spec fn views(v: Seq<MString>) -> Seq<Seq<u8>> { v.map_values(|m: MString| m@) }

pub proof fn lemma_views_len(v: Seq<MString>)
    ensures views(v).len() == v.len(),
{
}

/// `split(t)` pieces of a[p..], scanning at i (non-overlapping; empty pieces kept).
pub open spec fn split_rec(a: Seq<u8>, t: Seq<u8>, p: int, i: int) -> Seq<Seq<u8>>
    decreases a.len() - i when t.len() > 0
{
    if i + t.len() > a.len() { seq![a.subrange(p, a.len() as int)] }
    else if is_match(a, t, i) { seq![a.subrange(p, i)] + split_rec(a, t, i + t.len(), i + t.len()) }
    else { split_rec(a, t, p, i + 1) }
}

/// Mojo `split(t)` for a non-empty `t`.
pub open spec fn mojo_split(a: Seq<u8>, t: Seq<u8>) -> Seq<Seq<u8>> { split_rec(a, t, 0, 0) }

pub fn mstr_split(a: &MString, t: &MString) -> (r: Vec<MString>)
    requires t@.len() > 0,  // Mojo's empty-separator split is not modeled
    ensures views(r@) == mojo_split(a@, t@), r@.len() == mojo_split(a@, t@).len(),
{
    let mut r: Vec<MString> = Vec::new();
    let mut p: usize = 0;
    let mut i: usize = 0;
    while t.bytes.len() <= a.bytes.len() - i
        invariant
            t@.len() > 0, p <= i, i <= a@.len(),
            mojo_split(a@, t@) == views(r@) + split_rec(a@, t@, p as int, i as int),
        decreases a.bytes.len() - i,
    {
        if mstr_matches_at(a, t, i) {
            let piece = bytes_sub(a, p, i);
            let ghost v0 = views(r@);
            r.push(piece);
            proof {
                assert(views(r@) =~= v0.push(piece@));
                assert(v0 + (seq![piece@] + split_rec(a@, t@, i + t@.len(), i + t@.len()))
                    =~= v0.push(piece@) + split_rec(a@, t@, i + t@.len(), i + t@.len()));
            }
            i = i + t.bytes.len();
            p = i;
        } else {
            i = i + 1;
        }
    }
    let last = bytes_sub(a, p, a.bytes.len());
    let ghost v0 = views(r@);
    r.push(last);
    proof {
        assert(views(r@) =~= v0.push(last@));
        assert(v0 + seq![last@] =~= v0.push(last@));
        lemma_views_len(r@);
    }
    r
}

/// `split()` tokens of a[i..]: maximal runs of non-whitespace (`p` starts the current token when `intok`).
pub open spec fn wsplit_rec(a: Seq<u8>, p: int, i: int, intok: bool) -> Seq<Seq<u8>>
    decreases a.len() - i
{
    if i >= a.len() { if intok { seq![a.subrange(p, a.len() as int)] } else { Seq::empty() } }
    else if is_ws(a[i]) {
        if intok { seq![a.subrange(p, i)] + wsplit_rec(a, i + 1, i + 1, false) } else { wsplit_rec(a, i + 1, i + 1, false) }
    } else {
        if intok { wsplit_rec(a, p, i + 1, true) } else { wsplit_rec(a, i, i + 1, true) }
    }
}

/// Mojo `split()` (no separator): whitespace-separated tokens, no empty ones.
pub open spec fn mojo_split_ws(a: Seq<u8>) -> Seq<Seq<u8>> { wsplit_rec(a, 0, 0, false) }

pub fn mstr_split_ws(a: &MString) -> (r: Vec<MString>)
    ensures views(r@) == mojo_split_ws(a@), r@.len() == mojo_split_ws(a@).len(),
{
    let mut r: Vec<MString> = Vec::new();
    let mut p: usize = 0;
    let mut i: usize = 0;
    let mut intok = false;
    while i < a.bytes.len()
        invariant
            p <= i, i <= a@.len(),
            mojo_split_ws(a@) == views(r@) + wsplit_rec(a@, p as int, i as int, intok),
        decreases a.bytes.len() - i,
    {
        if is_ws_exec(a.bytes[i]) {
            if intok {
                let piece = bytes_sub(a, p, i);
                let ghost v0 = views(r@);
                r.push(piece);
                proof {
                    assert(views(r@) =~= v0.push(piece@));
                    assert(v0 + (seq![piece@] + wsplit_rec(a@, i + 1, i + 1, false))
                        =~= v0.push(piece@) + wsplit_rec(a@, i + 1, i + 1, false));
                }
            }
            intok = false;
            i = i + 1;
            p = i;
        } else {
            if !intok {
                p = i;
            }
            intok = true;
            i = i + 1;
        }
    }
    if intok {
        let piece = bytes_sub(a, p, a.bytes.len());
        let ghost v0 = views(r@);
        r.push(piece);
        proof {
            assert(views(r@) =~= v0.push(piece@));
            assert(v0 + seq![piece@] =~= v0.push(piece@));
        }
    } else {
        proof { assert(views(r@) + Seq::<Seq<u8>>::empty() =~= views(r@)); }
    }
    proof { lemma_views_len(r@); }
    r
}

pub open spec fn join_seq(sep: Seq<u8>, parts: Seq<Seq<u8>>) -> Seq<u8>
    decreases parts.len()
{
    if parts.len() == 0 { Seq::empty() }
    else if parts.len() == 1 { parts[0] }
    else { join_seq(sep, parts.drop_last()) + sep + parts.last() }
}

/// `sep.join(parts)`
pub fn mstr_join(sep: &MString, parts: &Vec<MString>) -> (r: MString)
    ensures r@ == join_seq(sep@, views(parts@)),
{
    let mut r = MString::empty();
    let mut i: usize = 0;
    while i < parts.len()
        invariant i <= parts@.len(), r@ == join_seq(sep@, views(parts@).subrange(0, i as int)),
        decreases parts.len() - i,
    {
        let ghost r0 = r@;
        proof {
            let s = views(parts@).subrange(0, i as int + 1);
            assert(s.drop_last() =~= views(parts@).subrange(0, i as int));
            assert(s.last() == parts@[i as int]@);
        }
        if i > 0 {
            mstr_append(&mut r, sep);
        }
        mstr_append(&mut r, &parts[i]);
        proof {
            if i == 0 {
                assert(r@ =~= views(parts@).subrange(0, 1)[0]);
            } else {
                assert(r@ =~= r0 + sep@ + parts@[i as int]@);
            }
        }
        i = i + 1;
    }
    proof { assert(views(parts@).subrange(0, parts@.len() as int) =~= views(parts@)); }
    r
}

// ---- ASCII case (Mojo's lower/upper/isupper/islower use Unicode tables; only ASCII strings are modeled)

pub open spec fn is_ascii(s: Seq<u8>) -> bool { forall|i: int| 0 <= i < s.len() ==> #[trigger] s[i] < 128 }
pub open spec fn lower_b(b: u8) -> u8 { if 65 <= b && b <= 90 { (b + 32) as u8 } else { b } }
pub open spec fn upper_b(b: u8) -> u8 { if 97 <= b && b <= 122 { (b - 32) as u8 } else { b } }
pub open spec fn mojo_lower(s: Seq<u8>) -> Seq<u8> { s.map_values(|b: u8| lower_b(b)) }
pub open spec fn mojo_upper(s: Seq<u8>) -> Seq<u8> { s.map_values(|b: u8| upper_b(b)) }
pub open spec fn is_up_b(b: u8) -> bool { 65 <= b && b <= 90 }
pub open spec fn is_lo_b(b: u8) -> bool { 97 <= b && b <= 122 }
/// Python's rule: at least one cased character, and no cased character of the other case.
pub open spec fn mojo_isupper(s: Seq<u8>) -> bool {
    (exists|i: int| 0 <= i < s.len() && #[trigger] is_up_b(s[i])) && (forall|i: int| 0 <= i < s.len() ==> !#[trigger] is_lo_b(s[i]))
}
pub open spec fn mojo_islower(s: Seq<u8>) -> bool {
    (exists|i: int| 0 <= i < s.len() && #[trigger] is_lo_b(s[i])) && (forall|i: int| 0 <= i < s.len() ==> !#[trigger] is_up_b(s[i]))
}

pub fn mstr_is_ascii(s: &MString) -> (r: bool)
    ensures r == is_ascii(s@),
{
    let mut i: usize = 0;
    while i < s.bytes.len()
        invariant i <= s@.len(), forall|j: int| 0 <= j < i ==> #[trigger] s@[j] < 128,
        decreases s.bytes.len() - i,
    {
        if s.bytes[i] >= 128 {
            return false;
        }
        i = i + 1;
    }
    true
}

pub fn mstr_case(s: &MString, up: bool) -> (r: MString)
    requires is_ascii(s@),
    ensures r@ == if up { mojo_upper(s@) } else { mojo_lower(s@) },
{
    let mut v: Vec<u8> = Vec::new();
    let mut i: usize = 0;
    while i < s.bytes.len()
        invariant
            i <= s@.len(), v@.len() == i,
            forall|j: int| 0 <= j < i ==> #[trigger] v@[j] == if up { upper_b(s@[j]) } else { lower_b(s@[j]) },
        decreases s.bytes.len() - i,
    {
        let b = s.bytes[i];
        let c = if up { if 97 <= b && b <= 122 { b - 32 } else { b } } else { if 65 <= b && b <= 90 { b + 32 } else { b } };
        v.push(c);
        i = i + 1;
    }
    let r = MString::from_bytes(v);
    proof { assert(r@ =~= if up { mojo_upper(s@) } else { mojo_lower(s@) }); }
    r
}

pub open spec fn same_b(up: bool, b: u8) -> bool { if up { is_up_b(b) } else { is_lo_b(b) } }
pub open spec fn other_b(up: bool, b: u8) -> bool { if up { is_lo_b(b) } else { is_up_b(b) } }

pub fn mstr_is_case(s: &MString, up: bool) -> (r: bool)
    requires is_ascii(s@),
    ensures r == if up { mojo_isupper(s@) } else { mojo_islower(s@) },
{
    let mut seen = false;
    let mut i: usize = 0;
    while i < s.bytes.len()
        invariant
            i <= s@.len(),
            seen == exists|j: int| 0 <= j < i && #[trigger] same_b(up, s@[j]),
            forall|j: int| 0 <= j < i ==> !#[trigger] other_b(up, s@[j]),
        decreases s.bytes.len() - i,
    {
        let b = s.bytes[i];
        let same = if up { 65 <= b && b <= 90 } else { 97 <= b && b <= 122 };
        let other = if up { 97 <= b && b <= 122 } else { 65 <= b && b <= 90 };
        if other {
            proof { assert(other_b(up, s@[i as int])); }
            return false;
        }
        if same {
            proof { assert(same_b(up, s@[i as int])); }
            seen = true;
        }
        i = i + 1;
    }
    proof {
        if up {
            assert(seen == exists|j: int| 0 <= j < s@.len() && #[trigger] is_up_b(s@[j])) by {
                if seen { let j = choose|j: int| 0 <= j < s@.len() && #[trigger] same_b(up, s@[j]); assert(is_up_b(s@[j])); }
                if exists|j: int| 0 <= j < s@.len() && #[trigger] is_up_b(s@[j]) {
                    let j = choose|j: int| 0 <= j < s@.len() && #[trigger] is_up_b(s@[j]); assert(same_b(up, s@[j]));
                }
            }
            assert forall|j: int| 0 <= j < s@.len() implies !#[trigger] is_lo_b(s@[j]) by { assert(!other_b(up, s@[j])); }
        } else {
            assert(seen == exists|j: int| 0 <= j < s@.len() && #[trigger] is_lo_b(s@[j])) by {
                if seen { let j = choose|j: int| 0 <= j < s@.len() && #[trigger] same_b(up, s@[j]); assert(is_lo_b(s@[j])); }
                if exists|j: int| 0 <= j < s@.len() && #[trigger] is_lo_b(s@[j]) {
                    let j = choose|j: int| 0 <= j < s@.len() && #[trigger] is_lo_b(s@[j]); assert(same_b(up, s@[j]));
                }
            }
            assert forall|j: int| 0 <= j < s@.len() implies !#[trigger] is_up_b(s@[j]) by { assert(!other_b(up, s@[j])); }
        }
    }
    seen
}

"""

STRING_COLLECTIONS = r"""

// ---------------------------------------------------------------- Phase 5a: String-keyed Dict / Set
// An association list in insertion order (Mojo iterates in insertion order); keys compare by bytes.
// Lookup is linear: only meaning is modeled, not speed.

/// Mojo `Dict[String, V]`.
#[verifier::reject_recursive_types(V)]
pub struct MDict_MString<V> {
    pub ks: Vec<MString>,
    pub vs: Vec<V>,
    pub m: Ghost<Map<Seq<u8>, V>>,
}

impl<V> View for MDict_MString<V> {
    type V = Map<Seq<u8>, V>;
    open spec fn view(&self) -> Map<Seq<u8>, V> { self.m@ }
}

pub proof fn lemma_views_index(v: Seq<MString>, i: int)
    requires 0 <= i < v.len(),
    ensures views(v)[i] == v[i]@, views(v).len() == v.len(),
{
}

pub proof fn lemma_views_push(v: Seq<MString>, x: MString)
    ensures views(v.push(x)) == views(v).push(x@),
{
    assert(views(v.push(x)) =~= views(v).push(x@));
}

pub proof fn lemma_views_remove(v: Seq<MString>, i: int)
    requires 0 <= i < v.len(),
    ensures views(v.remove(i)) == views(v).remove(i),
{
    assert(views(v.remove(i)) =~= views(v).remove(i));
}

/// Removing the only occurrence of x from a duplicate-free sequence.
pub proof fn lemma_remove_unique(s: Seq<Seq<u8>>, i: int)
    requires 0 <= i < s.len(), s.no_duplicates(),
    ensures
        s.remove(i).no_duplicates(),
        s.remove(i).len() == s.len() - 1,
        forall|y: Seq<u8>| #[trigger] s.remove(i).contains(y) <==> (s.contains(y) && y != s[i]),
{
    let r = s.remove(i);
    assert forall|a: int, b: int| 0 <= a < r.len() && 0 <= b < r.len() && a != b implies r[a] != r[b] by {
        let a0 = if a < i { a } else { a + 1 };
        let b0 = if b < i { b } else { b + 1 };
        assert(r[a] == s[a0] && r[b] == s[b0]);
    }
    assert forall|y: Seq<u8>| r.contains(y) <==> (s.contains(y) && y != s[i]) by {
        if r.contains(y) {
            let q = choose|q: int| 0 <= q < r.len() && r[q] == y;
            let q0 = if q < i { q } else { q + 1 };
            assert(s[q0] == y && q0 != i);
        }
        if s.contains(y) && y != s[i] {
            let q0 = choose|q: int| 0 <= q < s.len() && s[q] == y;
            assert(q0 != i);
            let q = if q0 < i { q0 } else { q0 - 1 };
            assert(r[q] == y);
        }
    }
}

impl<V> MDict_MString<V> {
    pub open spec fn wf(&self) -> bool {
        &&& self.ks@.len() == self.vs@.len()
        &&& views(self.ks@).no_duplicates()
        &&& forall|k: Seq<u8>| #![auto] self.m@.contains_key(k) <==> views(self.ks@).contains(k)
        &&& forall|i: int| #![auto] 0 <= i < self.ks@.len() ==> self.m@[self.ks@[i]@] == self.vs@[i]
    }

    /// Keys in iteration (insertion) order.
    pub open spec fn keys(&self) -> Seq<Seq<u8>> { views(self.ks@) }

    pub fn new() -> (r: Self)
        ensures r@ == Map::<Seq<u8>, V>::empty(), r.keys() == Seq::<Seq<u8>>::empty(), r.wf(),
    {
        let r = MDict_MString { ks: Vec::new(), vs: Vec::new(), m: Ghost(Map::empty()) };
        proof { assert(views(r.ks@) =~= Seq::<Seq<u8>>::empty()); }
        r
    }

    fn find(&self, k: &MString) -> (r: Option<usize>)
        ensures
            match r {
                Some(i) => i < self.ks@.len() && self.ks@[i as int]@ == k@,
                None => !views(self.ks@).contains(k@),
            },
    {
        let mut i: usize = 0;
        while i < self.ks.len()
            invariant i <= self.ks@.len(), forall|j: int| 0 <= j < i ==> #[trigger] self.ks@[j]@ != k@,
            decreases self.ks.len() - i,
        {
            if mstr_eq(&self.ks[i], k) {
                return Some(i);
            }
            i = i + 1;
        }
        proof {
            if views(self.ks@).contains(k@) {
                let j = choose|j: int| 0 <= j < views(self.ks@).len() && views(self.ks@)[j] == k@;
                lemma_views_index(self.ks@, j);
            }
        }
        None
    }

    pub fn len(&self) -> (r: usize)
        requires self.wf(),
        ensures r == self@.len(),
    {
        proof {
            views(self.ks@).unique_seq_to_set();
            assert(self.m@.dom() =~= views(self.ks@).to_set());
        }
        self.ks.len()
    }

    pub fn contains_key(&self, k: &MString) -> (r: bool)
        requires self.wf(),
        ensures r == self@.contains_key(k@),
    {
        match self.find(k) {
            Some(i) => {
                proof {
                    lemma_views_index(self.ks@, i as int);
                    assert(views(self.ks@)[i as int] == k@);
                    assert(views(self.ks@).contains(k@));
                }
                true
            }
            None => {
                proof { assert(!views(self.ks@).contains(k@)); }
                false
            }
        }
    }

    pub fn get(&self, k: &MString) -> (r: Option<&V>)
        requires self.wf(),
        ensures match r { Some(v) => self@.contains_key(k@) && *v == self@[k@], None => !self@.contains_key(k@) },
    {
        match self.find(k) {
            Some(i) => {
                proof {
                    lemma_views_index(self.ks@, i as int);
                    assert(views(self.ks@)[i as int] == k@);
                    assert(views(self.ks@).contains(k@));
                    assert(self.m@[self.ks@[i as int]@] == self.vs@[i as int]);
                }
                Some(&self.vs[i])
            }
            None => {
                proof { assert(!views(self.ks@).contains(k@)); }
                None
            }
        }
    }

    /// `d[k] = v`: a new key goes last; an existing key keeps its position.
    pub fn insert(&mut self, k: MString, v: V)
        requires old(self).wf(),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.insert(k@, v),
            final(self).keys() == if old(self)@.contains_key(k@) { old(self).keys() } else { old(self).keys().push(k@) },
    {
        let ghost gv = v;
        let ghost m0 = self.m@;
        let ghost k0 = self.ks@;
        let ghost v0 = self.vs@;
        match self.find(&k) {
            Some(i) => {
                self.vs.set(i, v);
                self.m = Ghost(m0.insert(k@, gv));
                proof {
                    lemma_views_index(k0, i as int);
                    assert(views(k0)[i as int] == k@);
                    assert(views(k0).contains(k@));
                    assert(m0.contains_key(k@));
                    assert(self.ks@ == k0);
                    assert forall|j: int| #![auto] 0 <= j < self.ks@.len() implies self.m@[self.ks@[j]@] == self.vs@[j] by {
                        if j != i as int {
                            lemma_views_index(k0, j);
                            assert(views(k0)[j] != views(k0)[i as int]);
                        }
                    }
                    assert forall|x: Seq<u8>| #![auto] self.m@.contains_key(x) <==> views(self.ks@).contains(x) by {
                        if x == k@ { assert(views(k0)[i as int] == x); }
                    }
                }
            }
            None => {
                let ghost kv = k@;
                proof { assert(!m0.contains_key(kv)); }
                self.ks.push(k);
                self.vs.push(v);
                self.m = Ghost(m0.insert(kv, gv));
                proof {
                    lemma_views_push(k0, self.ks@[k0.len() as int]);
                    assert(views(self.ks@) == views(k0).push(kv));
                    assert(views(self.ks@).no_duplicates()) by {
                        assert forall|a: int, b: int| 0 <= a < views(self.ks@).len() && 0 <= b < views(self.ks@).len() && a != b
                            implies views(self.ks@)[a] != views(self.ks@)[b] by {
                            if a == k0.len() as int { assert(views(k0).contains(views(k0)[b]) || b == a); }
                            if b == k0.len() as int { assert(views(k0).contains(views(k0)[a]) || b == a); }
                        }
                    }
                    assert forall|j: int| #![auto] 0 <= j < self.ks@.len() implies self.m@[self.ks@[j]@] == self.vs@[j] by {
                        if j < k0.len() {
                            lemma_views_index(k0, j);
                            assert(views(k0).contains(k0[j]@));
                            assert(k0[j]@ != kv);
                            assert(self.ks@[j] == k0[j]);
                        }
                    }
                    assert forall|x: Seq<u8>| #![auto] self.m@.contains_key(x) <==> views(self.ks@).contains(x) by {
                        assert(views(self.ks@).contains(x) <==> (views(k0).contains(x) || x == kv)) by {
                            if views(self.ks@).contains(x) {
                                let q = choose|q: int| 0 <= q < views(self.ks@).len() && views(self.ks@)[q] == x;
                                if q < k0.len() { assert(views(k0)[q] == x); }
                            }
                            if views(k0).contains(x) {
                                let q = choose|q: int| 0 <= q < views(k0).len() && views(k0)[q] == x;
                                assert(views(self.ks@)[q] == x);
                            }
                            if x == kv { assert(views(self.ks@)[k0.len() as int] == x); }
                        }
                    }
                }
            }
        }
    }

    pub fn key_count(&self) -> (r: usize)
        ensures r == self.keys().len(),
    {
        proof { lemma_views_len(self.ks@); }
        self.ks.len()
    }

    pub fn key_at(&self, i: usize) -> (r: MString)
        requires self.wf(), i < self.keys().len(),
        ensures r@ == self.keys()[i as int], self@.contains_key(r@),
    {
        proof {
            lemma_views_len(self.ks@);
            lemma_views_index(self.ks@, i as int);
            assert(views(self.ks@).contains(views(self.ks@)[i as int]));
        }
        self.ks[i].m2v_copy()
    }

    /// `d.pop(k)` (the caller checks presence: Mojo raises KeyError otherwise)
    pub fn pop(&mut self, k: &MString) -> (r: V)
        requires old(self).wf(), old(self)@.contains_key(k@),
        ensures
            final(self).wf(),
            r == old(self)@[k@], final(self)@ == old(self)@.remove(k@),
            final(self).keys().len() == old(self).keys().len() - 1,
            forall|y: Seq<u8>| final(self).keys().contains(y) <==> (old(self).keys().contains(y) && y != k@),
    {
        let ghost m0 = self.m@;
        let ghost k0 = self.ks@;
        let ghost v0 = self.vs@;
        let i = match self.find(k) { Some(i) => i, None => { proof { assert(false); } 0 } };
        proof { lemma_views_index(k0, i as int); }
        let _ = self.ks.remove(i);
        let r = self.vs.remove(i);
        self.m = Ghost(m0.remove(k@));
        proof {
            lemma_views_remove(k0, i as int);
            lemma_remove_unique(views(k0), i as int);
            lemma_views_len(k0);
            lemma_views_len(self.ks@);
            assert forall|j: int| #![auto] 0 <= j < self.ks@.len() implies self.m@[self.ks@[j]@] == self.vs@[j] by {
                let j0 = if j < i as int { j } else { j + 1 };
                assert(self.ks@[j] == k0[j0] && self.vs@[j] == v0[j0]);
                lemma_views_index(k0, j0);
                assert(views(k0)[j0] != views(k0)[i as int]);
            }
            assert forall|x: Seq<u8>| #![auto] self.m@.contains_key(x) <==> views(self.ks@).contains(x) by {
                assert(views(k0)[i as int] == k@);
                assert(m0.contains_key(x) <==> views(k0).contains(x));
                assert(views(self.ks@).contains(x) <==> (views(k0).contains(x) && x != views(k0)[i as int]));
            }
        }
        r
    }
}

/// Mojo `Set[String]`.
pub struct MSet_MString {
    pub ks: Vec<MString>,
}

impl View for MSet_MString {
    type V = Set<Seq<u8>>;
    open spec fn view(&self) -> Set<Seq<u8>> { views(self.ks@).to_set() }
}

impl MSet_MString {
    pub open spec fn wf(&self) -> bool { views(self.ks@).no_duplicates() }

    pub open spec fn keys(&self) -> Seq<Seq<u8>> { views(self.ks@) }

    pub fn new() -> (r: Self)
        ensures r@ == Set::<Seq<u8>>::empty(), r.keys() == Seq::<Seq<u8>>::empty(), r.wf(),
    {
        let r = MSet_MString { ks: Vec::new() };
        proof { assert(views(r.ks@) =~= Seq::<Seq<u8>>::empty()); assert(r@ =~= Set::<Seq<u8>>::empty()); }
        r
    }

    fn find(&self, k: &MString) -> (r: Option<usize>)
        ensures
            match r {
                Some(i) => i < self.ks@.len() && self.ks@[i as int]@ == k@,
                None => !views(self.ks@).contains(k@),
            },
    {
        let mut i: usize = 0;
        while i < self.ks.len()
            invariant i <= self.ks@.len(), forall|j: int| 0 <= j < i ==> #[trigger] self.ks@[j]@ != k@,
            decreases self.ks.len() - i,
        {
            if mstr_eq(&self.ks[i], k) {
                return Some(i);
            }
            i = i + 1;
        }
        proof {
            if views(self.ks@).contains(k@) {
                let j = choose|j: int| 0 <= j < views(self.ks@).len() && views(self.ks@)[j] == k@;
                lemma_views_index(self.ks@, j);
            }
        }
        None
    }

    pub fn len(&self) -> (r: usize)
        requires self.wf(),
        ensures r == self@.len(),
    {
        proof { views(self.ks@).unique_seq_to_set(); }
        self.ks.len()
    }

    pub fn contains(&self, k: &MString) -> (r: bool)
        ensures r == self@.contains(k@),
    {
        match self.find(k) {
            Some(i) => {
                proof { lemma_views_index(self.ks@, i as int); assert(views(self.ks@)[i as int] == k@); }
                true
            }
            None => false,
        }
    }

    pub fn insert(&mut self, k: MString)
        requires old(self).wf(),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.insert(k@),
            final(self).keys() == if old(self)@.contains(k@) { old(self).keys() } else { old(self).keys().push(k@) },
    {
        let ghost k0 = self.ks@;
        match self.find(&k) {
            Some(i) => {
                proof {
                    lemma_views_index(k0, i as int);
                    assert(views(k0)[i as int] == k@);
                    assert(self@ =~= old(self)@.insert(k@));
                }
            }
            None => {
                let ghost kv = k@;
                self.ks.push(k);
                proof {
                    lemma_views_push(k0, self.ks@[k0.len() as int]);
                    assert(views(self.ks@) == views(k0).push(kv));
                    assert(views(self.ks@).no_duplicates()) by {
                        assert forall|a: int, b: int| 0 <= a < views(self.ks@).len() && 0 <= b < views(self.ks@).len() && a != b
                            implies views(self.ks@)[a] != views(self.ks@)[b] by {
                            if a == k0.len() as int { assert(views(k0).contains(views(k0)[b]) || b == a); }
                            if b == k0.len() as int { assert(views(k0).contains(views(k0)[a]) || b == a); }
                        }
                    }
                    assert(self@ =~= old(self)@.insert(kv)) by {
                        assert forall|x: Seq<u8>| #[trigger] views(self.ks@).contains(x) <==> (views(k0).contains(x) || x == kv) by {
                            if views(self.ks@).contains(x) {
                                let q = choose|q: int| 0 <= q < views(self.ks@).len() && views(self.ks@)[q] == x;
                                if q < k0.len() { assert(views(k0)[q] == x); }
                            }
                            if views(k0).contains(x) {
                                let q = choose|q: int| 0 <= q < views(k0).len() && views(k0)[q] == x;
                                assert(views(self.ks@)[q] == x);
                            }
                            if x == kv { assert(views(self.ks@)[k0.len() as int] == x); }
                        }
                    }
                }
            }
        }
    }

    pub fn key_count(&self) -> (r: usize)
        ensures r == self.keys().len(),
    {
        proof { lemma_views_len(self.ks@); }
        self.ks.len()
    }

    pub fn key_at(&self, i: usize) -> (r: MString)
        requires self.wf(), i < self.keys().len(),
        ensures r@ == self.keys()[i as int], self@.contains(r@),
    {
        proof {
            lemma_views_len(self.ks@);
            lemma_views_index(self.ks@, i as int);
            assert(views(self.ks@).contains(views(self.ks@)[i as int]));
        }
        self.ks[i].m2v_copy()
    }

    pub fn remove(&mut self, k: &MString)
        requires old(self).wf(), old(self)@.contains(k@),
        ensures
            final(self).wf(),
            final(self)@ == old(self)@.remove(k@),
            final(self).keys().len() == old(self).keys().len() - 1,
            forall|y: Seq<u8>| final(self).keys().contains(y) <==> (old(self).keys().contains(y) && y != k@),
    {
        let ghost k0 = self.ks@;
        let i = match self.find(k) { Some(i) => i, None => { proof { assert(false); } 0 } };
        proof { lemma_views_index(k0, i as int); }
        let _ = self.ks.remove(i);
        proof {
            lemma_views_remove(k0, i as int);
            lemma_remove_unique(views(k0), i as int);
            lemma_views_len(k0);
            lemma_views_len(self.ks@);
            assert(views(k0)[i as int] == k@);
            assert(self@ =~= old(self)@.remove(k@));
        }
    }
}

"""

STRINGS_D = r"""

// ---------------------------------------------------------------- Phase D: atol, prefix/suffix removal, repetition,
// justification, is_ascii_digit. Exact Mojo 1.2 semantics (std/collections/string/string.mojo, string_span.mojo).

pub open spec fn is_dig(b: u8) -> bool { 48 <= b && b <= 57 }

/// atol's base-10 body: digits, each `_` directly after a digit, ending in a digit.
pub open spec fn atol_body_ok(t: Seq<u8>) -> bool {
    t.len() > 0 && is_dig(t[t.len() - 1])
        && forall|i: int| 0 <= i < t.len() ==> (is_dig(#[trigger] t[i]) || (t[i] == 95u8 && i > 0 && is_dig(t[i - 1])))
}

/// The digits of `t` as a number, `_` skipped.
pub open spec fn dval(t: Seq<u8>) -> int
    decreases t.len()
{
    if t.len() == 0 { 0 }
    else if t[t.len() - 1] == 95u8 { dval(t.drop_last()) }
    else { dval(t.drop_last()) * 10 + (if is_dig(t[t.len() - 1]) { t[t.len() - 1] - 48 } else { 0 }) }
}

pub proof fn lemma_dval_nonneg(t: Seq<u8>)
    ensures dval(t) >= 0,
    decreases t.len()
{
    if t.len() > 0 { lemma_dval_nonneg(t.drop_last()); }
}

/// `atol(s)` (base 10): None when Mojo raises. Leading and trailing POSIX whitespace (`is_ws`) is trimmed, one sign
/// is allowed, and the value must fit an Int.
pub open spec fn mojo_atol(s: Seq<u8>) -> Option<int> {
    let a = lws(s, 0);
    if a >= s.len() { None } else {
        let neg = s[a] == 45u8;
        let st = if s[a] == 43u8 || s[a] == 45u8 { a + 1 } else { a };
        let b = rws(s, s.len() as int);
        if st > b || !atol_body_ok(s.subrange(st, b)) { None } else { atol_val(neg, dval(s.subrange(st, b))) }
    }
}

/// The signed value of magnitude `d`, if it fits an Int.
pub open spec fn atol_val(neg: bool, d: int) -> Option<int> {
    let v = if neg { -d } else { d };
    if -0x8000_0000_0000_0000 <= v && v <= 0x7fff_ffff_ffff_ffff { Some(v) } else { None }
}

fn atol_parse(s: &MString) -> (r: Option<i64>)
    ensures
        match r { Some(v) => mojo_atol(s@) == Some(v as int), None => mojo_atol(s@) is None },
{
    let n = s.bytes.len();
    let a = lws_exec(s, 0);
    proof { lemma_lws(s@, 0); lemma_rws(s@, n as int); lemma_lws_rws(s@, 0, n as int); }
    if a >= n {
        return None;
    }
    let c = s.bytes[a];
    let neg = c == 45u8;
    let st: usize = if c == 43u8 || c == 45u8 { a + 1 } else { a };
    let b = rws_exec(s, n);
    if st >= b {
        proof { assert(s@.subrange(st as int, b as int).len() == 0); }
        return None;
    }
    let ghost t = s@.subrange(st as int, b as int);
    proof { assert(c == s@[a as int]); }
    let lim: u128 = if neg { 0x8000_0000_0000_0000u128 } else { 0x7fff_ffff_ffff_ffffu128 };
    // acc == min(dval(prefix), lim + 1)
    let mut acc: u128 = 0;
    let mut i: usize = st;
    while i < b
        invariant
            st <= i <= b, b <= n, n == s@.len(), t == s@.subrange(st as int, b as int),
            lim <= 0x8000_0000_0000_0000u128,
            acc as int == if dval(t.subrange(0, i - st)) <= lim + 1 { dval(t.subrange(0, i - st)) } else { lim + 1 },
            forall|j: int| 0 <= j < i - st ==> (is_dig(#[trigger] t[j]) || (t[j] == 95u8 && j > 0 && is_dig(t[j - 1]))),
            !atol_body_ok(t) ==> mojo_atol(s@) is None,
            atol_body_ok(t) ==> mojo_atol(s@) == atol_val(neg, dval(t)),
        decreases b - i,
    {
        let k: usize = i - st;
        let ch = s.bytes[i];
        proof {
            assert(t[k as int] == ch);
            assert(t.subrange(0, k as int + 1).drop_last() =~= t.subrange(0, k as int));
            assert(t.subrange(0, k as int + 1)[k as int] == ch);
            lemma_dval_nonneg(t.subrange(0, k as int));
        }
        if ch == 95u8 {
            if i == st || !(48u8 <= s.bytes[i - 1] && s.bytes[i - 1] <= 57u8) {
                proof {
                    if k > 0 { assert(t[k - 1] == s@[i - 1]); }
                    assert(!(is_dig(t[k as int]) || (t[k as int] == 95u8 && k > 0 && is_dig(t[k - 1]))));
                    assert(!atol_body_ok(t));
                }
                return None;
            }
            proof { assert(t[k - 1] == s@[i - 1]); }
        } else if 48u8 <= ch && ch <= 57u8 {
            let d = (ch - 48u8) as u128;
            let ghost p = dval(t.subrange(0, k as int));
            let nv: u128 = acc * 10 + d;
            proof {
                if p > lim + 1 {
                    assert(p * 10 + d >= p) by (nonlinear_arith) requires p >= 0, d >= 0;
                    assert(nv as int > lim as int + 1) by (nonlinear_arith) requires acc as int == lim + 1, nv == acc * 10 + d, lim >= 0;
                } else {
                    assert(acc as int == p);
                }
            }
            acc = if nv > lim + 1 { lim + 1 } else { nv };
        } else {
            proof {
                assert(!(is_dig(t[k as int]) || (t[k as int] == 95u8 && k > 0 && is_dig(t[k - 1]))));
                assert(!atol_body_ok(t));
            }
            return None;
        }
        i = i + 1;
    }
    proof { assert(t.subrange(0, (b - st) as int) =~= t); }
    let last = s.bytes[b - 1];
    if !(48u8 <= last && last <= 57u8) {
        proof { assert(t[t.len() - 1] == last); assert(!atol_body_ok(t)); }
        return None;
    }
    proof { assert(t[t.len() - 1] == last); assert(atol_body_ok(t)); lemma_dval_nonneg(t); }
    if acc > lim {
        return None;
    }
    if neg {
        if acc == 0x8000_0000_0000_0000u128 { Some(i64::MIN) } else { Some(-(acc as i64)) }
    } else {
        Some(acc as i64)
    }
}

/// Mojo's message for a string atol rejects (`_str_to_base_error`, and the "too large" note where Mojo's loop adds
/// it). Proofs know nothing about it.
#[verifier::external_body]
fn mojo_atol_error(s: &MString) -> MojoError {
    let b = &s.bytes;
    let base = format!("String is not convertible to integer with base 10: '{}'", std::string::String::from_utf8_lossy(b));
    let big = format!("{} String expresses an integer too large to store in Int.", base);
    let ws = |c: u8| c == 32 || (9 <= c && c <= 13) || (28 <= c && c <= 30);
    let n = b.len();
    let mut start = 0;
    while start < n && ws(b[start]) { start += 1; }
    if start >= n { return MojoError { msg: base }; }
    let neg = b[start] == b'-';
    if b[start] == b'+' || neg { start += 1; }
    if start >= n { return MojoError { msg: base }; }
    let limit: u128 = i64::MAX as u128 + if neg { 1 } else { 0 };
    let cutoff = limit / 10;
    let mut result: u128 = 0;
    let mut last_us = true;
    for pos in start..n {
        let c = b[pos];
        if c == b'_' {
            if last_us { return MojoError { msg: base }; }
            last_us = true;
            continue;
        }
        last_us = false;
        if !c.is_ascii_digit() { return MojoError { msg: base }; }
        let d = (c - b'0') as u128;
        if result > limit - d { return MojoError { msg: big }; }
        result += d;
        if pos + 1 < n && !ws(b[pos + 1]) {
            if result > cutoff { return MojoError { msg: big }; }
            result *= 10;
        }
    }
    MojoError { msg: base }
}

/// `atol(s)` / `Int(s)`: raises exactly when Mojo does; the value is exact.
pub fn mstr_atol(s: &MString) -> (r: Result<i64, MojoError>)
    ensures
        (r is Ok) == (mojo_atol(s@) is Some),
        r matches Ok(v) ==> mojo_atol(s@) == Some(v as int),
{
    match atol_parse(s) {
        Some(v) => Ok(v),
        None => Err(mojo_atol_error(s)),
    }
}

/// `Float64(s)` (`atof`): opaque to proofs (it may raise, with any value). The run parses a plain decimal
/// (`[+-]digits[.digits][e[+-]digits]`) with Rust's correctly rounded parser, as Mojo's; any other input stops
/// the run (Mojo's other accepted forms and its error message are not reproduced).
#[verifier::external_body]
pub fn mstr_atof(s: &MString) -> (r: Result<f64, MojoError>) {
    let b = &s.bytes;
    let mut i = 0;
    let n = b.len();
    if i < n && (b[i] == b'+' || b[i] == b'-') { i += 1; }
    let d0 = i;
    while i < n && b[i].is_ascii_digit() { i += 1; }
    let mut digits = i > d0;
    if i < n && b[i] == b'.' {
        i += 1;
        let f0 = i;
        while i < n && b[i].is_ascii_digit() { i += 1; }
        digits = digits || i > f0;
    }
    if digits && i < n && (b[i] == b'e' || b[i] == b'E') {
        let mut j = i + 1;
        if j < n && (b[j] == b'+' || b[j] == b'-') { j += 1; }
        let e0 = j;
        while j < n && b[j].is_ascii_digit() { j += 1; }
        if j > e0 { i = j; } else { digits = false; }
    }
    if !digits || i != n {
        mojo_opaque_unrun("Float64(String) of a string that is not a plain decimal");
    }
    match std::str::from_utf8(b).ok().and_then(|t| t.parse::<f64>().ok()) {
        Some(v) => Ok(v),
        None => { mojo_opaque_unrun("Float64(String)"); Ok(0.0) }
    }
}

pub open spec fn mojo_removeprefix(s: Seq<u8>, p: Seq<u8>) -> Seq<u8> {
    if starts_with(s, p) { s.subrange(p.len() as int, s.len() as int) } else { s }
}

pub open spec fn mojo_removesuffix(s: Seq<u8>, p: Seq<u8>) -> Seq<u8> {
    if p.len() > 0 && ends_with(s, p) { s.subrange(0, s.len() - p.len()) } else { s }
}

pub fn mstr_removeprefix(s: &MString, p: &MString) -> (r: MString)
    ensures r@ == mojo_removeprefix(s@, p@),
{
    if mstr_startswith(s, p) { bytes_sub(s, p.bytes.len(), s.bytes.len()) } else { s.m2v_copy() }
}

pub fn mstr_removesuffix(s: &MString, p: &MString) -> (r: MString)
    ensures r@ == mojo_removesuffix(s@, p@),
{
    if p.bytes.len() > 0 && mstr_endswith(s, p) { bytes_sub(s, 0, s.bytes.len() - p.bytes.len()) } else { s.m2v_copy() }
}

/// `s * n`: `n` copies of `s` (empty for `n <= 0`).
pub open spec fn repeat_seq(s: Seq<u8>, n: int) -> Seq<u8>
    decreases n
{
    if n <= 0 { Seq::empty() } else { repeat_seq(s, n - 1) + s }
}

pub fn mstr_repeat(s: &MString, n: i64) -> (r: MString)
    ensures r@ == repeat_seq(s@, n as int), r@.len() == if n <= 0 { 0 } else { n * s@.len() },
{
    let mut r = MString::empty();
    let mut i: i64 = 0;
    if n <= 0 {
        return r;
    }
    while i < n
        invariant 0 <= i <= n, r@ == repeat_seq(s@, i as int), r@.len() == i * s@.len(),
        decreases n - i,
    {
        proof { assert((i + 1) * s@.len() == i * s@.len() + s@.len()) by (nonlinear_arith); }
        r = mstr_concat(&r, s);
        i = i + 1;
    }
    r
}

/// `_justify(start, width, fill)`: `start` fill bytes, then `s`, then fill up to `width` bytes.
pub open spec fn mojo_justify(s: Seq<u8>, start: int, width: int, f: u8) -> Seq<u8> {
    if s.len() >= width { s }
    else { Seq::new(start as nat, |_i: int| f) + s + Seq::new((width - start - s.len()) as nat, |_i: int| f) }
}

/// The start of each justification (`ascii_rjust` 1, `ascii_ljust` 0, `ascii_center` 2).
pub open spec fn justify_start(kind: u8, len: int, width: int) -> int {
    if kind == 0 { 0 } else if kind == 1 { width - len } else { (width - len) / 2 }
}

fn push_fill(r: &mut Vec<u8>, f: u8, k: usize)
    ensures final(r)@ == old(r)@ + Seq::new(k as nat, |_i: int| f),
{
    let mut j: usize = 0;
    let ghost r0 = r@;
    while j < k
        invariant j <= k, r@ == r0 + Seq::new(j as nat, |_i: int| f),
        decreases k - j,
    {
        r.push(f);
        proof { assert(r0 + Seq::new((j + 1) as nat, |_i: int| f) =~= (r0 + Seq::new(j as nat, |_i: int| f)).push(f)); }
        j = j + 1;
    }
}

pub fn mstr_justify(s: &MString, kind: u8, width: i64, f: u8) -> (r: MString)
    ensures r@ == mojo_justify(s@, justify_start(kind, s@.len() as int, width as int), width as int, f),
{
    let len = s.bytes.len();
    if len as i128 >= width as i128 {
        return s.m2v_copy();
    }
    let w = width as usize;
    let pad = w - len;
    let start: usize = if kind == 0 { 0 } else if kind == 1 { pad } else { pad / 2 };
    let mut r: Vec<u8> = Vec::new();
    push_fill(&mut r, f, start);
    let mut j: usize = 0;
    let ghost r0 = r@;
    while j < len
        invariant j <= len, len == s@.len(), r@ == r0 + s@.subrange(0, j as int),
        decreases len - j,
    {
        r.push(s.bytes[j]);
        proof { assert(r0 + s@.subrange(0, j as int + 1) =~= (r0 + s@.subrange(0, j as int)).push(s@[j as int])); }
        j = j + 1;
    }
    proof { assert(s@.subrange(0, len as int) =~= s@); }
    push_fill(&mut r, f, w - start - len);
    MString::from_bytes(r)
}

/// `s.count_graphemes()`: for ASCII text every byte is one cluster except that "\r\n" is one (Unicode UAX #29);
/// other text needs Unicode's tables, which are not reproduced (the run stops). Opaque to proofs.
#[verifier::external_body]
pub fn mstr_count_graphemes(s: &MString) -> i64 {
    if s.bytes.iter().any(|b| *b >= 128) {
        mojo_opaque_unrun("count_graphemes() of non-ASCII text (Unicode segmentation is not reproduced)");
    }
    let crlf = s.bytes.windows(2).filter(|w| w[0] == 13 && w[1] == 10).count();
    (s.bytes.len() - crlf) as i64
}

pub open spec fn mojo_is_ascii_digit(s: Seq<u8>) -> bool {
    s.len() > 0 && forall|i: int| 0 <= i < s.len() ==> is_dig(#[trigger] s[i])
}

pub fn mstr_is_ascii_digit(s: &MString) -> (r: bool)
    ensures r == mojo_is_ascii_digit(s@),
{
    if s.bytes.len() == 0 {
        return false;
    }
    let mut i: usize = 0;
    while i < s.bytes.len()
        invariant i <= s@.len(), forall|j: int| 0 <= j < i ==> is_dig(#[trigger] s@[j]),
        decreases s.bytes.len() - i,
    {
        if !(48u8 <= s.bytes[i] && s.bytes[i] <= 57u8) {
            return false;
        }
        i = i + 1;
    }
    true
}

"""
