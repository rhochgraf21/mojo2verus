# verus-test: recursion.rs::mutable_reference_decreases_1
# verus-expect: ok
# Run with `exec_allows_no_decreases_clause`: `@partial` (Verus only warns).
@partial
@decreases(i)
def e(mut s: UInt64, i: UInt) -> UInt:
    if i > 0:
        return e(s, i - 1)
    else:
        return i
