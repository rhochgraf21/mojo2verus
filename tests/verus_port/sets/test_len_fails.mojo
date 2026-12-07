# verus-test: sets.rs::test_len_fails
# verus-expect: fail 1
# `Set<A>` (generic) is `Set[A]` with `A: KeyElement` (Mojo's Set element bound); `s.len()` is `len(s)`.
from std.collections import Set


@proof
def test_len[A: KeyElement](s1: Set[A], s2: Set[A]):
    prove(len(s1) == len(s2))  # FAILS
