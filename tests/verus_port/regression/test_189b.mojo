# verus-test: regression.rs::test_189b
# verus-expect: ok
# `Set<V>` is `Set[V]` (a vstd Set in specs); `assert(P) by { assert(Q); }` is `prove(Q)` then `prove(P)`.
# Explicit `different_set[Int32]` (mojo2verus cannot infer V from a Set argument).
from std.collections import Set

comptime SetI32 = Set[Int32]


@spec
def different_set[V: KeyElement](s: Set[V]) -> Set[V]:
    return s.copy()


@proof
def test_sets_1():
    var s1 = ghost({Int32(1)})
    prove(not (Int32(1) in different_set[Int32](Set[Int32]())))
    prove(exists(SetI32, lambda s3: different_set[Int32](s3) != s1))
