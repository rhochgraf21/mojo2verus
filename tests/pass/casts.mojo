@ensures(result == 44)
def narrow() -> UInt8:
    var x = 300
    return UInt8(x)


@ensures(result == -1)
def reinterpret() -> Int:
    return Int(UInt.MAX)


@requires(0 <= x and x < 256)
@ensures(result == x)
def roundtrip(x: Int) -> Int:
    return Int(UInt8(x))
