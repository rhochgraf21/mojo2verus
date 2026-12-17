# `align_up`'s stdlib body calls `ceildiv`. Using both used to leave an instance of `ceildiv` over mathematical ints
# behind, and the program was rejected. (`qa_math_generic_bodies` covers the same functions with --wrapping.)
from std.math import ceildiv, align_up


def main():
    print(ceildiv(7, 2), align_up(5, 4))
    var a = Int32(9)
    print(ceildiv(a, Int32(4)), align_up(a, Int32(4)))
