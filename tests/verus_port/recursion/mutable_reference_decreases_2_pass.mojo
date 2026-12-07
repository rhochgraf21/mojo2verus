# verus-test: recursion.rs::mutable_reference_decreases_2_pass
# verus-expect: ok
# Run with `exec_allows_no_decreases_clause`: `@partial`. `decreases *old(s)` is `@decreases(old(s))`.
@partial
@decreases(old(s))
def e(mut s: UInt64) -> UInt64:
    if s > 0:
        s = s - 1
        return e(s)
    else:
        return s
