# verus-test: recursion.rs::mutable_reference_no_decreases
# verus-expect: ok
# Run with `exec_allows_no_decreases_clause`: `@partial`. `&mut u64` is a `mut` argument, `usize` is `UInt`.
@partial
def e(mut s: UInt64, i: UInt) -> UInt:
    if i < 10:
        return e(s, i + 1)
    else:
        return i
