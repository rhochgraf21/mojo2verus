# verus-test: refs.rs::test_regression_115_mut_ref_pattern_case_2
# verus-expect: fail 1
# The unused `#[verifier::proof] x: int` parameter of `bar` is dropped (Mojo exec fns have no ghost parameters); `let (a, b) = ...` -> `var a, b = ...`.
@ensures(x == (not old(x)))
def foo(mut x: Bool) -> Tuple[UInt8, UInt8]:
    x = not x
    return (UInt8(0), UInt8(0))


def bar():
    var x = True
    var a, b = foo(x)
    prove(x == True)  # FAILS
