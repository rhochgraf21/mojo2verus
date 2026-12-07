# verus-test: mut_refs_loops.rs::no_iso_future_preserved_in_loop_nested
# verus-expect: ok
# `a: (&mut u64, &mut u64)` -> two `mut` arguments `a0`, `a1`; `*final(a.0)` -> `a0`.
# (`loop_isolation(false)` is what mojo2verus always emits.)
@partial
@ensures(a0 == 5)
def test(mut a0: UInt64, mut a1: UInt64):
    while True:
        a0 = 5
        return
