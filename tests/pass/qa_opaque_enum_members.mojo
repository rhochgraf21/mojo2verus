# Enum-like constants of opaque stdlib types (Level.INFO, FastMathFlag.NNAN): opaque values of the type.
from std.logger.logger import Level
from std.simd import FastMathFlag


def main() raises:
    print("start")
    var l = Level.INFO
    var f = FastMathFlag.NNAN
    print(l)
