# Floats are opaque to proofs (no claims about their values), but the code runs exactly as Mojo's.
@requires(len(xs) <= 1000)
@ensures(result >= 0)
def count_above(xs: List[Float64], t: Float64) -> Int:
    var c = 0
    for x in xs:
        invariant(c >= 0 and c <= loop_index())
        if x > t:
            c += 1
    return c


def mean(a: Float64, b: Float64) -> Float64:
    return (a + b) / 2


def main():
    var a: Float64 = 3.5
    var b: Float64 = 1.0
    var z: Float64 = 0.0
    print(a, b, 0.1, 1e20, 1e21, 1.0 / 3.0, -z, b / z, z / z, 123456789.0, 1e-5, 1e-4, 2.5e-7)
    print(a + b, a * 2.0, a < b, a == a, Float64(7), Float32(0.1), Float32(1.0) / Float32(3.0))
    var n = z / z
    print(n == n, n != n, n < a, mean(a, b))
    var xs: List[Float64] = [0.5, 2.5, 7.25, -1.0]
    print(count_above(xs, 1.0))
