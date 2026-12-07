# verus-test: refs.rs::mut_ref_coerce_to_ref_with_old_issue671
# verus-expect: ok
# `&u32` spec fn parameters are plain parameters; `final(a)` / `old(a)` passed as `&u32` -> `a` / `old(a)`.
@spec
def check_inc(a: UInt32, b: UInt32) -> Bool:
    return a == b + 1


@requires(a < 10)
@ensures(check_inc(a, old(a)))
def add1(mut a: UInt32):
    a = a + 1
