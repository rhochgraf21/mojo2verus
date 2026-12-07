# verus-test: closures.rs::test_fn_spec_type
# verus-expect: ok
@spec
def stuff(t: def(int) -> int, x: int) -> int:
    return t(x)


@proof
def some_proof():
    var y = stuff(lambda (x: int) -> int: x + 1, 5)
    prove(y == 6)
