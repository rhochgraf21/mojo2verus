# verus-test: examples/bitvector_basic.rs
# verus-expect: ok
# A `#[verifier::bit_vector] proof fn` is a lemma whose body proves its ensures by(bit_vector).
# `!a` on integers is Mojo's `~a`; `128u8 as i8` is the wrapping cast `Int8(UInt8(128))`.
@proof
@ensures(forall(UInt32, lambda a, b: trigger(a & b) == b & a))
@ensures(forall(UInt32, lambda a, b, c: trigger((a & b) & c) == a & (b & c)))
@ensures(forall(UInt32, lambda a: trigger(a & a) == a))
@ensures(forall(UInt32, lambda a: trigger(a & 0) == 0))
@ensures(forall(UInt32, lambda a: trigger(a & UInt32(0xFFFFFFFF)) == a))
def bit_and32_auto():
    prove(forall(UInt32, lambda a, b: trigger(a & b) == b & a), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger((a & b) & c) == a & (b & c)), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a & a) == a), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a & 0) == 0), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a & UInt32(0xFFFFFFFF)) == a), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a, b: trigger(a | b) == b | a))
@ensures(forall(UInt32, lambda a, b, c: trigger((a | b) | c) == a | (b | c)))
@ensures(forall(UInt32, lambda a: trigger(a | a) == a))
@ensures(forall(UInt32, lambda a: trigger(a | 0) == a))
@ensures(forall(UInt32, lambda a: trigger(a | UInt32(0xFFFFFFFF)) == UInt32(0xFFFFFFFF)))
def bit_or32_auto():
    prove(forall(UInt32, lambda a, b: trigger(a | b) == b | a), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger((a | b) | c) == a | (b | c)), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a | a) == a), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a | 0) == a), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a | UInt32(0xFFFFFFFF)) == UInt32(0xFFFFFFFF)), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a, b: trigger(a ^ b) == b ^ a))
@ensures(forall(UInt32, lambda a, b, c: trigger((a ^ b) ^ c) == a ^ (b ^ c)))
@ensures(forall(UInt32, lambda a: trigger(a ^ a) == 0))
@ensures(forall(UInt32, lambda a: trigger(a ^ 0) == a))
@ensures(forall(UInt32, lambda a: trigger(a ^ UInt32(0xFFFFFFFF)) == ~a))
def bit_xor32_auto():
    prove(forall(UInt32, lambda a, b: trigger(a ^ b) == b ^ a), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger((a ^ b) ^ c) == a ^ (b ^ c)), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a ^ a) == 0), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a ^ 0) == a), by=bit_vector)
    prove(forall(UInt32, lambda a: trigger(a ^ UInt32(0xFFFFFFFF)) == ~a), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a: trigger(~(~a)) == a))
@ensures(~UInt32(0) == UInt32(0xFFFFFFFF))
def bit_not32_auto():
    prove(forall(UInt32, lambda a: trigger(~(~a)) == a), by=bit_vector)
    prove(~UInt32(0) == UInt32(0xFFFFFFFF), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a: trigger(a >> UInt32(0)) == a))
def bit_lshr32_auto():
    prove(forall(UInt32, lambda a: trigger(a >> UInt32(0)) == a), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a: trigger(a << UInt32(0)) == a))
def bit_shl32_auto():
    prove(forall(UInt32, lambda a: trigger(a << UInt32(0)) == a), by=bit_vector)


@proof
@ensures(forall(UInt32, lambda a, b: trigger(a & (a | b)) == a))
@ensures(forall(UInt32, lambda a, b: trigger(a | (a & b)) == a))
@ensures(forall(UInt32, lambda a, b, c: trigger(a & (b | c)) == (a & b) | (a & c)))
@ensures(forall(UInt32, lambda a, b, c: trigger(a & (b ^ c)) == (a & b) ^ (a & c)))
@ensures(forall(UInt32, lambda a, b, c: trigger(a | (b & c)) == (a | b) & (a | c)))
@ensures(forall(UInt32, lambda a, b: trigger(~(a & b)) == ~a | ~b))
@ensures(forall(UInt32, lambda a, b: trigger(~(a | b)) == ~a & ~b))
def bit_property32_auto():
    prove(forall(UInt32, lambda a, b: trigger(a & (a | b)) == a), by=bit_vector)
    prove(forall(UInt32, lambda a, b: trigger(a | (a & b)) == a), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger(a & (b | c)) == (a & b) | (a & c)), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger(a & (b ^ c)) == (a & b) ^ (a & c)), by=bit_vector)
    prove(forall(UInt32, lambda a, b, c: trigger(a | (b & c)) == (a | b) & (a | c)), by=bit_vector)
    prove(forall(UInt32, lambda a, b: trigger(~(a & b)) == ~a | ~b), by=bit_vector)
    prove(forall(UInt32, lambda a, b: trigger(~(a | b)) == ~a & ~b), by=bit_vector)


@proof
def test9(b1: UInt32, b2: UInt32, b3: UInt32):
    use_lemma(bit_and32_auto())
    prove(b1 & 0xFF < 0x100, by=bit_vector)
    prove(0xFF & b1 < 0x100)
    var zero = UInt32(0)
    prove(zero & b3 == 0)


@proof
def test10(a: UInt8, b: UInt8):
    prove(implies((a & b) == 0, (a | b) == (a + b) and (a + b) < 256), by=bit_vector)


@proof
def test11(x: UInt32, y: UInt32):
    prove(UInt64(x) ^ UInt64(y) == UInt64(x ^ y))


@proof
def test_usize(x: UInt, y: UInt, z: UInt):
    prove(((x & y) & z) == (x & (y & z)), by=bit_vector)


@proof
def test_signed(x: Int8, y: Int8, z: Int8, u: UInt8):
    prove(~(x & y) == (~x | ~y), by=bit_vector)
    prove((~z) == (~Int32(z)), by=bit_vector)
    prove(iff((z & Int8(UInt8(128))) != 0, z < 0), by=bit_vector)
    prove(u > -1, by=bit_vector)
    prove(implies(u > 128, u > x), by=bit_vector)


@proof
def prove_associativity(a: UInt8, b: Int8, c: UInt8):
    prove((a + b) + c == a + (b + c), by=bit_vector)
