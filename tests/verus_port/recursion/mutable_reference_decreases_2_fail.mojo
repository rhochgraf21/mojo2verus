# verus-test: recursion.rs::mutable_reference_decreases_2_fail
# verus-expect: fail 1
# `decreases *old(s)` is `@decreases(old(s))`.
@decreases(old(s))
def e(mut s: UInt64) -> UInt64:
    s = s - 1  # FAILS
    return e(s)
