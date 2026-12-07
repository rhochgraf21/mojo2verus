# verus-test: maps.rs::test1_fails2
# verus-expect: fail 1
# See maps/test1.mojo for the mapping; `equal(m1, m2)` is `==`.
@proof
def test_map():
    var s1 = ghost({1, 2, 3})
    var m1 = ghost({k: 10 * k for k in s1})
    prove(m1[2] == 20)
    var s2 = ghost({1, 3, 2})
    var m2 = ghost({k: 3 * k + 8 * k for k in s2})
    prove(m1 == m2)  # FAILS
