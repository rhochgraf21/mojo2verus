# verus-test: bitvector.rs::div_signed_overflow
# verus-expect: ok
# Spec division is mathematical; Euclidean and floor division agree on these operands.
def div_signed_overflow():
    prove(Int8(-128) // Int8(-1) == 128, by=bit_vector)
    prove(Int8(-128) // Int8(-1) == 128)

    prove(Int16(-32768) // Int16(-1) == 32768, by=bit_vector)
    prove(Int16(-32768) // Int16(-1) == 32768)

    prove(Int32(-2147483648) // Int32(-1) == 2147483648, by=bit_vector)
    prove(Int32(-2147483648) // Int32(-1) == 2147483648)
