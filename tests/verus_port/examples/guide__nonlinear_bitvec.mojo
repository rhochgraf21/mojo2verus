# verus-test: examples/guide/nonlinear_bitvec.rs
# verus-expect: ok
# `proof fn .. by (nonlinear_arith)` is @nonlinear; `proof fn .. by (bit_vector)` is a lemma whose
# body proves its ensures by bit_vector. `!a` is Mojo's `~a`.
@proof
@requires(x <= 8 and y <= 8)
def bound_check(x: UInt32, y: UInt32, z: UInt32):
    prove(x * y <= 100, by=nonlinear, requires=(x <= 10, y <= 10))
    prove(x * y <= 1000)


@proof
@nonlinear
@requires(x <= 8 and y <= 8)
@ensures(x * y <= 64)
def bound_check2(x: UInt32, y: UInt32, z: UInt32):
    pass


@proof
@ensures(forall(UInt32, lambda a, b: trigger(~(a & b)) == ~a | ~b))
@ensures(forall(UInt32, lambda a, b: trigger(~(a | b)) == ~a & ~b))
def de_morgan_auto():
    prove(forall(UInt32, lambda a, b: trigger(~(a & b)) == ~a | ~b), by=bit_vector)
    prove(forall(UInt32, lambda a, b: trigger(~(a | b)) == ~a & ~b), by=bit_vector)


def test_passes(b: UInt32):
    prove(b & 7 == b % 8, by=bit_vector)
    prove(b & 0xFF < 0x100, by=bit_vector)


@requires(x == y)
def test_success(x: UInt32, y: UInt32):
    prove(x & 3 == y & 3, by=bit_vector, requires=(x == y,))


@spec
def get_bit(val: UInt32, index: UInt32) -> Bool:
    return UInt32(0x1) & (val >> index) == 1


def test_get_bit():
    prove(get_bit(UInt32(128), UInt32(7)), by=bit_vector)


def main():
    pass
