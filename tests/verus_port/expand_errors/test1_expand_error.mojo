# verus-test: expand_errors.rs::test1_expand_error
# verus-expect: fail 1
# `--expand-errors` notes (the EXPAND-ERRORS spans) are not compared; only the verification error is.
@spec
def is_good_integer(z: int) -> Bool:
    return z >= 0 and z != 5


@proof
def test_expansion_easy():
    var x: int = 5
    prove(is_good_integer(x))  # FAILS
