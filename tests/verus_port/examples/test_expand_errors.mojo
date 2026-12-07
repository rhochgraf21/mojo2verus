# verus-test: examples/test_expand_errors.rs
# verus-expect: fail 13
# expand-errors example (expected to fail). Partial port: the functions over uninterpreted spec
# functions (test, test_ret, test2, test_let), the external_body struct (test12), the enum Foo
# tests (test_match3, test13..test18; `Bar` has no payload type for a Variant), hide (test_opaque3)
# and the reveal_with_fuel tests are omitted. Each kept function has one failing assertion.
@proof
@requires(m is not None)
def test_match(m: Optional[int]):
    prove(m.value() == 5 if m is not None else False)  # FAILS


@proof
def test3(a: Bool, b: Bool):
    prove(iff(a, b))  # FAILS


@proof
def test_xor(a: Bool, b: Bool):
    prove(a ^ b)  # FAILS


@proof
def test4(a: Optional[UInt8], b: Optional[UInt8]):
    prove(a == b)  # FAILS


@fieldwise_init
struct X(Copyable):
    var a: UInt32
    var b: Bool
    var c: UInt64


@proof
def test5(a: X, b: X):
    prove(a == b)  # FAILS


@proof
def test6(a: Optional[UInt64], b: UInt64):
    prove(a == Optional[UInt64](b))  # FAILS


@proof
def test7(a: Optional[UInt64], b: UInt64):
    prove(Optional[UInt64](b) == a)  # FAILS


@proof
def test8(a: Optional[UInt64], b: UInt64):
    prove(a == None)  # FAILS


@proof
def test9(a: Optional[UInt64], b: UInt64):
    prove(None == a)  # FAILS


@proof
def test10(a: Optional[UInt64], b: UInt64):
    prove(Optional[UInt64]() == Optional[UInt64](b))  # FAILS


@proof
def test11(a: UInt64, b: UInt64):
    prove(Optional[UInt64](a) == Optional[UInt64](b))  # FAILS


@spec
@opaque
def some_opaque() -> Bool:
    return False


@proof
def test_opaque1():
    prove(some_opaque())  # FAILS


@proof
def test_opaque2():
    reveal(some_opaque)
    prove(some_opaque())  # FAILS


def main():
    pass
