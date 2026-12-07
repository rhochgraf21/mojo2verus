# Phase D: std.bit results are exact and bounded: proofs can use 0 <= pop_count(x) <= 64 and, for x > 0,
# bit_width(x) >= 1 (so prev_power_of_two's shift is in range).
from std.bit import pop_count, bit_width, prev_power_of_two


@ensures(result >= 0 and result <= 64)
def ones(x: Int) -> Int:
    return pop_count(x)


@requires(x > 0)
@ensures(result >= 1 and result <= 64)
def width(x: Int) -> Int:
    return bit_width(x)


@requires(x > 0)
def floor_pow(x: UInt32) -> UInt32:
    return prev_power_of_two(x)


def main():
    print(ones(255), width(1000), floor_pow(1000))
