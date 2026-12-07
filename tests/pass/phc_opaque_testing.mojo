# std.testing assertions are precise since Phase D (each raises exactly when its check fails); before, they were
# opaque calls with an opaque `SourceLocation` type. The differential run is now comparable.
from std.testing import assert_equal, assert_true


def main() raises:
    print("checking")
    assert_equal(1 + 1, 2)
    assert_true(3 > 2)
    print("done")
