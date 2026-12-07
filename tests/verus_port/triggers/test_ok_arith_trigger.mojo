# verus-test: triggers.rs::test_ok_arith_trigger
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def some_fn(a: nat) -> nat:
    ...


@proof
@ensures(forall(nat, lambda a, b: trigger(some_fn(a + b)) == 10))
def quant():
    assume(False)
