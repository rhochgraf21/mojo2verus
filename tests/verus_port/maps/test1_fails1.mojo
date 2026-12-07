# verus-test: maps.rs::test1_fails1
# verus-expect: fail 1
# See maps/test1.mojo for the mapping.
@proof
def test_map():
    var s1 = ghost({1, 2, 3})
    var m1 = ghost({k: 10 * k for k in s1})
    prove(m1[2] == 20)
    prove(m1[4] == 40)  # FAILS
    var s2 = ghost({1, 3, 2})
    var m2 = ghost({k: 3 * k + 7 * k for k in s2})
    prove(m1 == m2)
