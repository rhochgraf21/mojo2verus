# expect-stage: verus
# expect-error: assertion failed
# expect-mojo: 10
# gcd runs its stdlib body exactly, but the body (a loop) is not verified: proofs know nothing about the result.
from std.math import gcd


def main():
    var g = gcd(12, 18)
    prove(g == 6)
    print(g)
