# Phase D: a passing assertion is a fact proofs may use (after `assert_equal(k, 3)` the code continues only if
# k == 3), because the assertion raises exactly when the check fails.
from std.testing import assert_equal, assert_true


@ensures(result == 6)
def double_checked(k: Int) raises -> Int:
    assert_equal(k, 3)
    assert_true(k > 0)
    return k + k


def main() raises:
    print(double_checked(3))
