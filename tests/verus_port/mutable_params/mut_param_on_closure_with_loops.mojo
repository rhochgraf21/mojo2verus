# verus-test: mutable_params.rs::mut_param_on_closure_with_loops
# verus-expect: fail 5
# Closures with `mut x: u64` parameters are nested `def`s with a `var x: UInt64` argument; `x` in
# `ensures` is the value passed in. `loop` is `while True:`; `exec_allows_no_decreases_clause` is `@partial`
# (`loop_isolation(true)` has no Mojo counterpart: mojo2verus always emits `loop_isolation(false)`).
# `cond()` is `@trusted`: opaque to callers like a Verus exec fn without `ensures` (no spec twin).
@trusted
def cond() -> Bool:
    return True


def test():
    @ensures(x == result)
    def r(var x: UInt64) -> UInt64:
        var z = x
        x = 5
        return z


def test_fails():
    @ensures(x == result)  # FAILS
    def r(var x: UInt64) -> UInt64:
        x = 5
        return 5


@partial
def test_loop():
    @partial
    @ensures(x == result)
    def r(var x: UInt64) -> UInt64:
        while True:
            return x


@partial
def test_loop_fails0():
    @partial
    @ensures(x == result)  # FAILS (requires invariant relating x to old(x))
    def r(var x: UInt64) -> UInt64:
        while True:
            var z = x
            x = 5
            return z


@partial
def test_loop_fails():
    @partial
    @ensures(x == result)  # FAILS
    def r(var x: UInt64) -> UInt64:
        while True:
            x = 5
            return 5


@partial
def test_loop_fails2():
    @partial
    @ensures(x == result)  # FAILS
    def r(var x: UInt64) -> UInt64:
        x = 1
        while True:
            decreases(0)
            var z = x
            return z


@partial
def test_loop_fails3():
    @partial
    @ensures(x == result)  # FAILS
    def r(var x: UInt64) -> UInt64:
        while True:
            if cond():
                var z = x
                return z
            else:
                x = 1
