# verus-test: regression.rs::assert_forall_trigger_regression_824
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body; `assert forall ... by { }` is `prove(forall(...))`.
@spec
@trusted
def f(x: UInt32) -> Bool:
    ...


@proof
@requires(forall(Int, lambda i: trigger(f(a[i]))))
def test(a: List[UInt32]):
    prove(forall(Int, lambda i: trigger(f(a[i]))))
