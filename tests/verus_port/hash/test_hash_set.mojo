# verus-test: hash.rs::test_hash_set
# verus-expect: ok
# `HashSet<u32>` is `Set[UInt32]` (a vstd Set in specs); `m@ == Set::empty()` is `len(m) == 0`;
# `is_empty()` is `not m`; `insert(x) -> bool` is `m.insert(x) is None` (Mojo returns the displaced
# equal element); `contains` is `in`; `get(&x)` has no Mojo counterpart (a Set has no element
# lookup), so `match m.get(&6)` is `if 6 in m`; `remove(&x) -> bool` (no panic) is `x in m`
# followed by `discard(x)`; `clear()` is `clear()`.
from std.collections import Set


def test():
    var m = Set[UInt32]()
    prove(len(m) == 0)

    var b = not m
    prove(b)

    var res = m.insert(3) is None
    prove(res)
    _ = m.insert(6)

    b = not m
    prove(not b)

    res = m.insert(3) is None
    prove(not res)

    b = UInt32(3) in m
    prove(b)

    var n = len(m)
    prove(n == 2)

    if UInt32(6) in m:
        prove(UInt32(6) == 6)
    else:
        prove(False)

    res = UInt32(6) in m
    m.discard(6)
    prove(res)
    res = UInt32(6) in m
    m.discard(6)
    prove(not res)
    prove(not (UInt32(6) in m))
    prove(UInt32(3) in m)

    m.clear()
    prove(not (UInt32(3) in m))
    b = UInt32(3) in m
    prove(not b)
