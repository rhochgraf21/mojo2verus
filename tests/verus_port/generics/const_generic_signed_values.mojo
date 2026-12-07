# verus-test: generics.rs::const_generic_signed_values
# verus-expect: ok
@spec
def i8_value[N: Int8]() -> Int8:
    return N


@spec
def i16_value[N: Int16]() -> Int16:
    return N


@spec
def i32_value[N: Int32]() -> Int32:
    return N


@spec
def i64_value[N: Int64]() -> Int64:
    return N


@spec
def i128_value[N: Int128]() -> Int128:
    return N


@spec
def isize_value[N: Int]() -> Int:
    return N


@spec
def u8_value[N: UInt8]() -> UInt8:
    return N


@spec
def u128_value[N: UInt128]() -> UInt128:
    return N


@proof
def test():
    prove(i8_value[-1]() == -1)
    prove(i8_value[-128]() == -128)
    prove(i8_value[127]() == 127)
    prove(i16_value[-32768]() == -32768)
    prove(i32_value[-1]() == -1)
    prove(i64_value[-1]() == -1)
    prove(i128_value[-1]() == -1)
    prove(i128_value[Int128.MIN]() == Int128.MIN)
    prove(i128_value[Int128.MAX]() == Int128.MAX)
    prove(isize_value[-1]() == -1)
    prove(u8_value[255]() == 255)
    prove(u128_value[UInt128.MAX]() == UInt128.MAX)
