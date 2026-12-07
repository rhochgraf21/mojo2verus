# expect-stage: verus
# log2_floor(UInt8(0)) wraps around to 255 in Mojo; outside @wrapping that wrap-around is an obligation, so an
# unconstrained argument does not verify.
from std.bit import log2_floor


def lg(x: UInt8) -> UInt8:
    return log2_floor(x)


def main():
    print(lg(8))
