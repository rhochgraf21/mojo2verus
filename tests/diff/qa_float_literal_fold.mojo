# FloatLiteral arithmetic is exact at compile time in Mojo: `3.0 * (4.0 / 3.0 - 1.0)` is 1.0 and `0.1 + 0.2` is 0.3;
# the value is rounded once, when it becomes a Float64 (or Float32). Runtime float arithmetic rounds each step.
comptime count = 64


def main():
    var a = 3.0 * (4.0 / 3.0 - 1.0)
    var b = 0.1 + 0.2
    var c = 1.0 / 3.0
    var d: Float32 = 0.1 + 0.2
    var e = 2 * 0.1
    var f = 1e308 * 10.0 / 10.0
    var x = 0.1
    print(a, b, c, d, e, f, x + 0.2)
    var count = 3  # a local may reuse a comptime constant's name
    print(count)
