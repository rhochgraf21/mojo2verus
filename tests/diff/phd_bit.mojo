# Phase D: std.bit on integer scalars (Int, UInt8, Int8, UInt32), including 0, negatives and the type bounds;
# translated with --wrapping, where Mojo's own wrap-around (log2_floor(UInt8(0)) == 255) is reproduced.
# next_power_of_two of an unsigned value above 2^(bits-1) is left out: Mojo shifts by the full width there.
# check-flags: --wrapping
from std.bit import count_leading_zeros, count_trailing_zeros, pop_count, bit_not, bit_width, log2_floor, log2_ceil
from std.bit import next_power_of_two, prev_power_of_two


def show_int(x: Int):
    print(x, count_leading_zeros(x), count_trailing_zeros(x), pop_count(x), bit_not(x), bit_width(x), log2_floor(x),
          log2_ceil(x), next_power_of_two(x), prev_power_of_two(x))


@requires(x <= 128)
def show_u8(x: UInt8):
    print(x, count_leading_zeros(x), count_trailing_zeros(x), pop_count(x), bit_not(x), bit_width(x), log2_floor(x),
          log2_ceil(x), next_power_of_two(x), prev_power_of_two(x))


def show_i8(x: Int8):
    print(x, count_leading_zeros(x), count_trailing_zeros(x), pop_count(x), bit_not(x), bit_width(x), log2_floor(x),
          log2_ceil(x), next_power_of_two(x), prev_power_of_two(x))


def main():
    var xs: List[Int] = [0, 1, 2, 3, 5, 8, -1, -2, -8, 9223372036854775807, -9223372036854775808,
                         4611686018427387905, 4611686018427387904]
    for x in xs:
        show_int(x)
    var bs: List[UInt8] = [0, 1, 2, 127, 128]
    for b in bs:
        show_u8(b)
    var cs: List[Int8] = [0, 1, -1, -128, 127, 64, 65, -3]
    for c in cs:
        show_i8(c)
    var w: UInt32 = 4096
    print(count_trailing_zeros(w), pop_count(w), count_leading_zeros(w))
