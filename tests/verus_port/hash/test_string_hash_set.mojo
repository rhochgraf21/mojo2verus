# verus-test: hash.rs::test_string_hash_set
# verus-expect: ok
# `StringHashSet` is `Set[String]`; see hash/test_hash_set.mojo and hash/test_string_hash_map.mojo for
# the mapping. `m.get(six.as_str())` matched against `Some(v)` with `v@ == six@` is `if six in m`.
from std.collections import Set


def test():
    var m = Set[String]()
    prove(len(m) == 0)

    var b = not m
    prove(b)

    var three = String("three")
    var six = String("six")

    var res = m.insert(three) is None
    prove(res)

    b = not m
    prove(not b)

    _ = m.insert(six)

    res = m.insert(String("three")) is None
    prove(not res)

    prove(not (three == six))

    b = three in m
    prove(b)

    prove(len(m) == 2)
    var n = len(m)
    prove(n == 2)

    if six in m:
        prove(six == six)
    else:
        prove(False)

    res = six in m
    m.discard(six)
    prove(res)
    res = six in m
    m.discard(six)
    prove(not res)
    prove(not (six in m))
    prove(three in m)

    m.clear()
    prove(not (three in m))
    b = three in m
    prove(not b)
