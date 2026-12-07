# expect-stage: verus
# next_power_of_two(UInt8(129)) shifts 1 by the full 8 bits: Mojo's result there is unspecified (observed 0 for
# UInt8(129), 1 for UInt16(65535)), so the translation requires the shift amount to be below the bit width.
from std.bit import next_power_of_two


def up(x: UInt8) -> UInt8:
    return next_power_of_two(x)


def main():
    print(up(5))
