# verus-test: triggers.rs::test_recommends_regression_163
# verus-expect: fail 1
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def some_fn(a: int) -> Bool:
    ...


@proof
@ensures(forall(Int, lambda a, b: trigger(a * b) == b * a))
@ensures(forall(Int, lambda a: some_fn(a)))  # FAILS
def p():
    pass
