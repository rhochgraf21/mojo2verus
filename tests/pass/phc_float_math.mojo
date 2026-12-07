# Phase C: float math. sqrt, floor, ceil and copysign are exact in IEEE 754, so the translation computes them (the
# output is compared with Mojo); sin is opaque without an executable model, so the run is compared up to it.
# The overloads are generic over DType and width (`where dtype.is_floating_point()`).
from std.math import sqrt, floor, ceil, copysign, sin


def main():
    var x = 2.0
    print(sqrt(x), floor(2.7), ceil(-2.5), copysign(3.0, -1.0))
    var y: Float32 = 10.0
    print(sqrt(y))
    print(sin(x) < 2.0)
