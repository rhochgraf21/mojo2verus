# verus-test: option.rs::test_unwrap_expect
# verus-expect: ok
# `unwrap()` and `expect(msg)` both map to `.value()` (Mojo's Optional has no `expect`).
@fieldwise_init
struct Err(Copyable):
    var error_code: Int


@proof
def test_option():
    var ok_option = ghost(Optional[Int8](Int8(1)))
    prove(ok_option is not None)
    prove(ok_option.value() == 1)
    var ok_option2 = ghost(Optional[Int8](Int8(1)))
    prove(ok_option2 is not None)
    prove(ok_option2.value() == 1)
    var none_option = ghost(Optional[Int8](None))
    prove(none_option is None)
