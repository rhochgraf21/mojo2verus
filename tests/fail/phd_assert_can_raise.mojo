# expect-stage: verus
# An assertion on an unconstrained value can fail: a function promising never to raise cannot contain it.
from std.testing import assert_equal


@ensures_err(False)
def check(k: Int) raises -> Int:
    assert_equal(k, 3)
    return k
