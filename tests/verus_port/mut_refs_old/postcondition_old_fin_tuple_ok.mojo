# verus-test: mut_refs_old.rs::postcondition_old_fin_tuple_ok
# verus-expect: ok
# `x: (&mut u64, &mut u64)` -> two `mut` arguments `x0`, `x1`; `*final(x.1)` -> `x1`, `*old(x.1)` -> `old(x1)`.
@requires(x1 < 10)
@ensures(x1 == old(x1) + 1)
def test(mut x0: UInt64, mut x1: UInt64):
    x1 = x1 + 1
