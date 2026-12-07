# verus-test: dafny_axioms.rs::set_axiom_03
# verus-expect: ok
# `Set<A>` -> `Set[A]` (a Mojo Set is always finite, so `requires s.finite()` is dropped);
# `s.insert(a)` -> `s | {a}`, `s.remove(a)` -> `s - {a}`, `s.contains(a)` -> `a in s`.
from std.collections import Set


@proof
@ensures(implies(a in s, len(s - {a}) == len(s) - 1) and implies(not (a in s), len(s) == len(s - {a})))
def lemma_set_remove_len_contains[A: KeyElement](s: Set[A], a: A):
    pass
