# verus-test: bitvector.rs::test_functions
# verus-expect: ok
# A `#[verifier(bit_vector)] proof fn` is a lemma whose body proves its ensures by(bit_vector) from its requires.
# `let u: u32;` (declared, never assigned) is `var u: UInt32`.
comptime LIFE: UInt32 = 42


@spec
def shifter(u: UInt32) -> UInt32:
    return u >> 1


@spec
def xor(u: UInt32, v: UInt32) -> UInt32:
    return u & v


def test():
    var u: UInt32
    var v: UInt32
    prove(shifter(LIFE) == 21, by=bit_vector)
    prove(xor(UInt32(u + v), UInt32(v + u)) == UInt32(u + v), by=bit_vector)
    prove(forall(UInt32, lambda i: shifter(i) == i // 2), by=bit_vector)


@spec
def get_bit64(u: UInt64, index: UInt64) -> Bool:
    return (UInt64(0x1) & (u >> index)) == 1


@proof
@ensures(get_bit64(UInt64(1), UInt64(0)))
def myproof():
    prove(get_bit64(UInt64(1), UInt64(0)), by=bit_vector)


@spec
def set_bit64(u: UInt64, index: UInt64, bit: Bool) -> UInt64:
    if bit:
        return u | UInt64(1) << index
    else:
        return u & (~(UInt64(1) << index))


@proof
@requires(bv_new == set_bit64(bv_old, index, bit))
@requires(index < 64)
@ensures(get_bit64(bv_new, index) == bit)
@ensures(forall(UInt64, lambda loc2: implies(loc2 < 64 and loc2 != index, get_bit64(bv_new, loc2) == get_bit64(bv_old, loc2))))
def set_bit64_proof(bv_new: UInt64, bv_old: UInt64, index: UInt64, bit: Bool):
    prove(get_bit64(bv_new, index) == bit and
          forall(UInt64, lambda loc2: implies(loc2 < 64 and loc2 != index, get_bit64(bv_new, loc2) == get_bit64(bv_old, loc2))),
          by=bit_vector, requires=(bv_new == set_bit64(bv_old, index, bit), index < 64))


@proof
def use_proof(bv_new: UInt64, bv_old: UInt64, index: UInt64, bit: Bool, loc2: UInt64):
    assume(bv_new == set_bit64(bv_old, index, bit))
    assume(index < 64)
    assume(loc2 < 64 and loc2 != index)
    use_lemma(set_bit64_proof(bv_new, bv_old, index, bit))
    prove(get_bit64(bv_new, loc2) == get_bit64(bv_old, loc2))


@spec
def bv_shift(u: UInt32) -> UInt32:
    return u >> 1


def test_assert_quantifiers_still_trigger(x: UInt32):
    prove(forall(UInt32, lambda u: bv_shift(u) <= u), by=bit_vector)
    prove(bv_shift(x) <= x)
