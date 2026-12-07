# verus-test: mutable_params.rs::mutation_nested_loop
# verus-expect: fail 1
# `cond()` is `@trusted`: opaque to callers like a Verus exec fn without `ensures` (no spec twin).
@trusted
def cond() -> Bool:
    return True


@partial
@ensures(result == x)
def test(var x: UInt64) -> UInt64:
    while True:
        if cond():
            return x  # FAILS

        while True:
            if cond():
                x = 20
            if cond():
                break
