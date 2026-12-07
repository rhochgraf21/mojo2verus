# verus-test: generics.rs::const_generic_signed_soundness
# verus-expect: fail 2
@spec
def value[N: Int8]() -> Int8:
    return N


@proof
@ensures(False)
def bad():
    prove(value[-1]() == 255)  # FAILS


@ensures(result == N)
def get[N: Int8]() -> Int8:
    return N


@ensures(result > 0)  # FAILS
def run() -> Int8:
    return get[-1]()
