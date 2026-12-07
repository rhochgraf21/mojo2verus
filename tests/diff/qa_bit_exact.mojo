# check-flags: --wrapping
# std.bit bit_reverse, byte_swap, rotate_bits_left/right[shift] (negative and over-width shifts) on scalars of
# every width and signedness: exact at run time, opaque to proofs.
from std.bit import bit_reverse, byte_swap, rotate_bits_left, rotate_bits_right


def main():
    var a = UInt8(0b00010110)
    var b = Int16(0x1234)
    var c = Int32(-2)
    var d = UInt64(1)
    print(bit_reverse(a), byte_swap(b), bit_reverse(c), byte_swap(c), bit_reverse(d))
    print(rotate_bits_left[3](a), rotate_bits_right[3](a), rotate_bits_left[-2](b), rotate_bits_right[17](b))
    print(rotate_bits_left[1](c), rotate_bits_right[1](c), rotate_bits_left[63](d), byte_swap(UInt8(7)))
    print(bit_reverse(7), rotate_bits_left[2](Int(-1)))
