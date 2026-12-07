# verus-test: std.rs::assert_eq_fails
# verus-expect: fail 2
def test1(x: UInt64):
    assert x == 3  # FAILS


def test2(x: UInt64):
    assert x != 3, "x is not 3"  # FAILS
