# verus-test: bitvector.rs::bit_vector_usize_as_64bit
# verus-expect: fail 4
# `global size_of usize == 8`: Mojo's `UInt` is always 64-bit.
@proof
def test1(x: UInt):
    prove(x & x == x, by=bit_vector)


@proof
def test2(y: UInt):
    prove((y >> 32) == UInt(0))  # FAILS


@proof
def test3(y: UInt):
    prove((y >> 32) == UInt(0), by=bit_vector)  # FAILS


@proof
def test4(x: UInt):
    prove(UInt64(~x) == (~UInt64(x)), by=bit_vector)


@proof
def test5(x: UInt):
    prove((x >> 32) == UInt(0))  # FAILS


@proof
def test6(x: UInt):
    prove((x >> 32) == UInt(0), by=bit_vector)  # FAILS


@proof
def test7(x: UInt):
    prove(((UInt(1) << 35) >> 34) == UInt(2), by=bit_vector)
