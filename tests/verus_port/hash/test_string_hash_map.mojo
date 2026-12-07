# verus-test: hash.rs::test_string_hash_map
# verus-expect: ok
# `StringHashMap<i8>` is `Dict[String, Int8]`; `"three".to_owned()` is `String("three")`; `clone()` is
# an implicit String copy; `reveal_strlit` has no counterpart (Mojo literals are transparent);
# `three@ =~= six@` is `three == six`; `as_str()` is the String itself. Other operations as in
# hash/test_hash_map.mojo.
from std.collections import Dict


def test():
    var m = Dict[String, Int8]()
    prove(len(m) == 0)

    var b = not m
    prove(b)

    var three = String("three")
    var six = String("six")
    m[three] = 4

    b = not m
    prove(not b)

    m[six] = -8
    prove(not (three == six))
    prove(m[three] == 4)

    b = three in m
    prove(b)

    prove(len(m) == 2)
    var n = len(m)
    prove(n == 2)

    var v = m.get(six)
    if v:
        prove(v.value() == -8)
    else:
        prove(False)

    _ = m.pop(six, 0)
    prove(not (six in m))
    prove(three in m)

    m.clear()
    prove(not (three in m))
    b = three in m
    prove(not b)
