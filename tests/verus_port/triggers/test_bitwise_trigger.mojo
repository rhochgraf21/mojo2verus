# verus-test: triggers.rs::test_bitwise_trigger
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def f(u: UInt8) -> Bool:
    ...


@proof
def test():
    prove(forall(UInt8, lambda i: trigger(f(i)) or trigger(i >> 2) == i >> 2))
