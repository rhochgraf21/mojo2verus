# verus-test: mutable_params.rs::mutation_conditional_cases
# verus-expect: fail 6
# `loop {}` is `while True: pass`; `exec_allows_no_decreases_clause` is `@partial`. `cond()` is `@trusted`
# (opaque to callers, as a Verus exec fn without `ensures` is; otherwise mojo2verus would give it a spec twin).
@trusted
def cond() -> Bool:
    return True


@partial
@ensures(result == x)
def test1(var x: UInt64) -> UInt64:
    if cond():
        x = 20
        while True:
            pass
    else:
        while True:
            return x  # ok


@partial
@ensures(result == x)
def test2(var x: UInt64) -> UInt64:
    if cond():
        while True:
            return x  # ok
    else:
        x = 20
        while True:
            pass


@partial
@ensures(result == x)
def test3(var x: UInt64) -> UInt64:
    if cond():
        while True:
            pass
    else:
        x = 20
        while True:
            return x  # FAILS


@partial
@ensures(result == x)
def test4(var x: UInt64) -> UInt64:
    if cond():
        x = 20
        while True:
            return x  # FAILS
    else:
        while True:
            pass


@partial
@ensures(result == x)
def test5(var x: UInt64) -> UInt64:
    if cond():
        x = 20
    else:
        pass

    while True:
        return x  # FAILS


@partial
@ensures(result == x)
def test6(var x: UInt64) -> UInt64:
    if cond():
        x = 20

    while True:
        return x  # FAILS


@partial
@ensures(result == x)
def test7(var x: UInt64) -> UInt64:
    if cond():
        pass
    else:
        x = 20

    while True:
        return x  # FAILS


@partial
@ensures(result == x)
def test8(var x: UInt64) -> UInt64:
    x = 20

    if cond():
        pass
    else:
        pass

    while True:
        return x  # FAILS
