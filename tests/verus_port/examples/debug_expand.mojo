# verus-test: examples/debug_expand.rs
# verus-expect: fail
# expect-failures example. Partial port: everything using `enum Message` (Quit(bool) and Write(bool)
# share a payload type, so it is not a Mojo Variant), hide, closed module functions and
# reveal_with_fuel is omitted. Kept: test_expansion_very_easy, _easy, _match, _negate and
# proof_test_are_equal (custom_err messages dropped); each fails.
@proof
def test_expansion_very_easy():
    var x = ghost(5)
    prove(x >= 0 and x != 5)


@spec
def is_good_integer(z: int) -> Bool:
    return z >= 0 and z != 5


@proof
def test_expansion_easy():
    var x = ghost(5)
    prove(is_good_integer(x))


@spec
def is_good_opt(opt: Optional[int]) -> Bool:
    if opt is not None:
        return opt.value() > 10
    return True


@proof
def test_expansion_match():
    var x = ghost(Optional[int](5))
    var y = ghost(Optional[int](4))
    prove(is_good_opt(x))


@spec
def is_good_integer_5(x: int) -> Bool:
    return not (x < 0 or not (x != 5))


@proof
def test_expansion_negate():
    prove(is_good_integer_5(5))


@spec
def are_equal(x: int, y: int) -> Bool:
    return x == y


@spec
def less_than(z: int, w: int) -> Bool:
    return z <= w


@proof
def proof_test_are_equal(x: int, y: int, z: int, w: int):
    prove(are_equal(x, y))
    prove(less_than(z, w))
