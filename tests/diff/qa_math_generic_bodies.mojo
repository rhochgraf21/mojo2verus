# check-flags: --wrapping
# Generic stdlib bodies instantiated with bound parameters (ceildiv[T], align_up/align_down[dtype, width]) run
# exactly, as Mojo computes them (signed ceildiv is -(a // -b)).
from std.math import ceildiv, align_up, align_down


def main():
    print(ceildiv(7, 2), ceildiv(-7, 2), ceildiv(7, -2), align_up(5, 4), align_down(5, 4), align_up(8, 4))
    var a = Int32(9)
    print(ceildiv(a, Int32(4)), align_up(a, Int32(4)))
