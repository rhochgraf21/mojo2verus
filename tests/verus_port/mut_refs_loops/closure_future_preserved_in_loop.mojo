# verus-test: mut_refs_loops.rs::closure_future_preserved_in_loop
# verus-expect: ok
# Closures -> nested `def`s; `a: &mut u64` -> `mut a: UInt64`, `*final(a)` -> `a`; `&mut (u64, u64)` ->
# `mut a: Tuple[UInt64, UInt64]`. `loop` -> `while True:`, `exec_allows_no_decreases_clause` -> `@partial`
# (`loop_isolation(true)` has no counterpart: mojo2verus always emits `loop_isolation(false)`).
# `cond()` is `@trusted` (opaque, like a Verus exec fn without `ensures`).
@partial
def test():
    @partial
    @ensures(a == 5)
    def c(mut a: UInt64):
        while True:
            a = 5
            return


@trusted
def cond() -> Bool:
    return True


@partial
def test2():
    @partial
    @ensures(a == 5)
    def c(mut a: UInt64):
        while True:
            a = 20
            if cond():
                break

        a = 5


@partial
def test3():
    @partial
    @ensures(a == (UInt64(5), UInt64(6)))
    def c(mut a: Tuple[UInt64, UInt64]):
        while True:
            a[0] = 20
            if cond():
                break

        a[0] = 5
        a[1] = 6
