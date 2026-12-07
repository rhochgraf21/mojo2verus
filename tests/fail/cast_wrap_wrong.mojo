# expect-error: postcondition not satisfied
# Casts wrap in Mojo: UInt8(300) is 44, not 300 (or 255).
@ensures(result == 255)
def narrow() -> UInt8:
    var x = 300
    return UInt8(x)
