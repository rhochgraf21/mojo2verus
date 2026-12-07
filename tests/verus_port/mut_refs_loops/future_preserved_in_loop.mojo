# verus-test: mut_refs_loops.rs::future_preserved_in_loop
# verus-expect: ok
# `a: &mut u64` -> `mut a: UInt64`; `*final(a)` -> `a`; `&mut (u64, u64)` -> `mut a: Tuple[UInt64, UInt64]`,
# `a.0 = 20` -> `a[0] = 20`. `loop` -> `while True:`, `exec_allows_no_decreases_clause` -> `@partial`
# (`loop_isolation(true)` has no counterpart: mojo2verus always emits `loop_isolation(false)`).
# `cond()` is `@trusted` (opaque, like a Verus exec fn without `ensures`).
@partial
@ensures(a == 5)
def test(mut a: UInt64):
    while True:
        a = 5
        return


@trusted
def cond() -> Bool:
    return True


@partial
@ensures(a == 5)
def test2(mut a: UInt64):
    while True:
        a = 20
        if cond():
            break

    a = 5


@partial
@ensures(a == (UInt64(5), UInt64(6)))
def test3(mut a: Tuple[UInt64, UInt64]):
    while True:
        a[0] = 20
        if cond():
            break

    a[0] = 5
    a[1] = 6
