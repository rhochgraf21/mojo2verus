# verus-test: never_type.rs::coercion_in_exec
# verus-expect: fail 1
# Rust `!` -> Mojo's `Never` return type; the user `enum Option<V>` -> `Optional[UInt64]`
# (`x == Option::Some(res)` -> `x is not None and x.value() == result`); `match` arms -> `if`.
def never_returns() -> Never:
    while True:
        pass


@ensures(x is not None and x.value() == result)
def stuff(x: Optional[UInt64]) -> UInt64:
    if x is not None:
        return x.value()
    else:
        never_returns()


@ensures(x is not None and x.value() == result)
def stuff_fails(x: Optional[UInt64]) -> UInt64:
    var x2: UInt64
    if x is not None:
        x2 = x.value()
    else:
        never_returns()
    prove(False)  # FAILS
    return x2
