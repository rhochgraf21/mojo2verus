def main():
    var a: Float64 = 3.5
    var b: Float64 = 1.0
    var z: Float64 = 0.0
    print(a, b, 0.1, 1e20, 1e21, 1.0 / 3.0, -z, b / z, z / z, 123456789.0, 1e-5, 1e-4, 2.5e-7)
    print(a + b, a * 2.0, a < b, a == a, Float64(7), Float32(0.1), Float32(1.0) / Float32(3.0))
    print(Int(a), Int(-a))
    var n = z / z
    print(n == n, n != n, n < a)
