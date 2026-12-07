# verus-test: dafny_axioms.rs::set_axiom_02
# verus-expect: ok
# `Set<A>` -> `Set[A]` (a Mojo Set is always finite, so `requires s.finite()` is dropped);
# `s.insert(a)` -> `s | {a}`, `s.remove(a)` -> `s - {a}`, `s.contains(a)` -> `a in s`.
from std.collections import Set


@proof
@ensures(implies(not (a in s), len(s | {a}) == len(s) + 1))
def lemma_set_insert_diff_len[A: KeyElement](s: Set[A], a: A):
    pass
