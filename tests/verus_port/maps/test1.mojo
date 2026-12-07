# verus-test: maps.rs::test1
# verus-expect: ok
# `Set::empty().insert(..)` chains are ghost set literals; `Map::new(s, |k| e)` is
# `{k: e for k in s}`; `map![k => v, ..]` is a dict literal; `m.index(k)` is `m[k]`;
# `=~=` and `equal` are `==` (extensional in specs); `a ==> b` is `implies(a, b)`.
@proof
def test_map():
    var s1 = ghost({1, 2, 3})
    var m1 = ghost({k: 10 * k for k in s1})
    prove(m1[2] == 20)
    var s2 = ghost({1, 3, 2})
    var m2 = ghost({k: 3 * k + 7 * k for k in s2})
    prove(m1 == m2)
    var m3 = ghost({10: implies(True, False), 20: implies(False, True)})
    prove(not m3[10])
    prove(m3[20])
    var m4 = ghost({10: implies(True, False), 20: implies(False, True),})
    prove(not m4[10])
    prove(m4[20])


@proof
def testfun_eq():
    var s = ghost({1, 2, 3})
    var m1 = ghost({x: x + 4 for x in s})
    var m2 = ghost({y: y + (2 + 2) for y in s})
    # m1 and m2 are equal even without extensional equality:
    prove(m1 == m2)
