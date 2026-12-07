# expect-stage: verus
# The message of a failing assertion is not modeled (Mojo's has colors and the source location): a proof about
# it fails.
from std.testing import assert_equal


def main():
    try:
        assert_equal(1, 2)
    except e:
        var m = String(e)
        assert m == "boom"
