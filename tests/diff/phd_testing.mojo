# Phase D: precise std.testing. Each assertion is the check its stdlib body makes, and raises exactly when it fails;
# `with assert_raises([contains=...])` requires the body to raise (an error not containing the text propagates).
# `String(e)` of an Error is its message.
from std.testing import assert_equal, assert_true, assert_false, assert_not_equal, assert_raises


def boom(x: Int) raises -> Int:
    if x > 2:
        raise Error("too big: " + String(x))
    return x


def main() raises:
    var x = 1 + 2
    assert_equal(x, 3)
    assert_equal(x, 3, "x should be three")
    assert_true(x > 2)
    assert_false(x > 5, msg="not that big")
    assert_not_equal(x, 4)
    assert_equal(String("ab"), "ab")
    with assert_raises():
        _ = boom(5)
    with assert_raises(contains="too big"):
        _ = boom(7)
    with assert_raises():
        assert_equal(x, 4)
    try:
        _ = boom(9)
    except e:
        print(String(e))
    print("all passed")
