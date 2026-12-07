# check-flags: --wrapping
# Phase D: `TestSuite.discover_tests[__functions_in_module()]().run()` runs every `test_*` function in order (a failure
# is recorded and the others still run), then raises if one failed. Every test function is verified; the timed
# report Mojo prints on success is not reproduced, so the run is compared up to it.
from std.testing import assert_equal, assert_true, TestSuite


def add(a: Int, b: Int) -> Int:
    return a + b


def test_add() raises:
    print("in test_add")
    assert_equal(add(2, 3), 5)


def test_positive() raises:
    assert_true(add(1, 1) > 0)
    print("in test_positive")


def helper_not_a_test():
    print("never")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
