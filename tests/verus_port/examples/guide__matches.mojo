# verus-test: examples/guide/matches.rs
# verus-expect: ok
# `x matches Some(x) ==> r matches Some(r) && r <= x` on Option<u8> is stated with Optional's
# `is not None` / `.value()`. The tuple match becomes the equivalent if/elif chain.
def main():
    pass


@ensures(implies(x is not None, result is not None and result.value() <= x.value()))
@ensures(implies(y is not None, result is not None and result.value() <= y.value()))
@ensures(result == x or result == y)
def option_min(x: Optional[UInt8], y: Optional[UInt8]) -> Optional[UInt8]:
    if x is not None and y is not None:
        return x.value() if x.value() <= y.value() else y.value()
    elif x is not None:
        return x
    elif y is not None:
        return y
    return None
