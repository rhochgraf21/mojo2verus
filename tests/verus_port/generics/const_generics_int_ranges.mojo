# verus-test: generics.rs::const_generics_int_ranges
# verus-expect: fail 1
@proof
def test[N: UInt8]():
    prove(0 <= N)
    prove(N <= 255)


@proof
def test2[N: UInt8]():
    prove(N < 255)  # FAILS


@proof
def test3[N: UInt]():
    prove(0 <= N)
    prove(N <= UInt.MAX)
