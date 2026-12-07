# Found by tests/qa/fuzz.py (seed 25): Mojo evaluates an expression made only of integer literals at compile
# time with arbitrary precision (IntLiteral), so intermediate results do not wrap even under @wrapping.
@wrapping
def f() -> Int:
    return 1 * ((9223372036854775807 * (-5)) % ((-318416271083007559) | 1))


@wrapping
def g(x: Int) -> Int:
    return x * 9223372036854775807 + (9223372036854775807 + 9223372036854775807 - 9223372036854775807)


def main():
    var a = f()
    var b = (1 << 70) >> 68
    prove(b == 4)
    print(a, b, g(2), 7 * (1 << 62) // (1 << 61))
