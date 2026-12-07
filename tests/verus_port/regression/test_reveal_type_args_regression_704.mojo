# verus-test: regression.rs::test_reveal_type_args_regression_704
# verus-expect: ok
# `trait X {}` + `impl X for int` -> a Mojo trait bound that `Int` satisfies (Intable);
# `x: impl X` is a compile-time parameter.
@spec
@opaque
def foo[T: Intable](x: T) -> Bool:
    return True


@proof
def test():
    reveal(foo)
    prove(foo(3))
