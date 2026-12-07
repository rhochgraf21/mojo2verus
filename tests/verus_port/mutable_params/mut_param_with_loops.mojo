# verus-test: mutable_params.rs::mut_param_with_loops
# verus-expect: fail 5
# Rust `mut x: u64` (by-value mutable parameter) is a Mojo `var x: UInt64` argument; `x` in `ensures`
# is the value passed in. `loop` is `while True:`; `exec_allows_no_decreases_clause` is `@partial`.
# (`loop_isolation(true)` has no Mojo counterpart: mojo2verus always emits `loop_isolation(false)`.)
# `cond()` is `@trusted`: opaque to callers like a Verus exec fn without `ensures` (no spec twin).
@trusted
def cond() -> Bool:
    return True


@ensures(x == result)
def test(var x: UInt64) -> UInt64:
    var z = x
    x = 5
    return z


@ensures(x == result)
def test_fails(var x: UInt64) -> UInt64:
    x = 5
    return 5  # FAILS


@partial
@ensures(x == result)
def test_loop(var x: UInt64) -> UInt64:
    while True:
        return x


@partial
@ensures(x == result)
def test_loop_fails0(var x: UInt64) -> UInt64:
    while True:
        var z = x
        x = 5
        return z  # FAILS (requires invariant relating x to old(x))


@partial
@ensures(x == result)
def test_loop_fails(var x: UInt64) -> UInt64:
    while True:
        x = 5
        return 5  # FAILS


@partial
@ensures(x == result)
def test_loop_fails2(var x: UInt64) -> UInt64:
    x = 1
    while True:
        var z = x
        return z  # FAILS


@partial
@ensures(x == result)
def test_loop_fails3(var x: UInt64) -> UInt64:
    while True:
        if cond():
            var z = x
            return z  # FAILS
        else:
            x = 1
