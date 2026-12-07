# expect-stage: verus
# An opaque stdlib function has no specification: nothing is known about its result (Mojo's gcd(12, 18) is 6, but
# a proof cannot use it).
from std.math import gcd


def main():
    var g = gcd(12, 18)
    assert g == 6
