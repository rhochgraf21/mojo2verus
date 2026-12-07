# verus-test: triggers.rs::test_nested
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def f(x: int) -> Bool:
    ...


@spec
@trusted
def g(x: int) -> Bool:
    ...


@proof
def test():
    # trigger for outer quantifier should be f(x)
    # trigger for inner quantifier should be g(y) (and NOT include f(x))
    assume(forall(Int, lambda x: forall(Int, lambda y: trigger(f(x)) and trigger(g(y)))))

    var t = ghost(f(3))
    var u = ghost(g(4))
    prove(f(3) and g(4))
