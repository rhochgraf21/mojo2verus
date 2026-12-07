# verus-test: sets.rs::test_len
# verus-expect: ok
# `Set<A>` (generic) is `Set[A]` with `A: KeyElement` (Mojo's Set element bound); `s.len()` is `len(s)`.
from std.collections import Set


@proof
def test_len[A: KeyElement](s: Set[A]):
    prove(len(s) >= 0)
