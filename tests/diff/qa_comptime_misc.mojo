# check-flags: --wrapping
# Small compile-time constructs from the manual's examples:
# - a local comptime type alias, used as a constructor
# - a comptime call of a user function whose body is `return <comptime expression>`
# - `has_accelerator()` (False: translations target the CPU host)
# - `Array.length`, the `{}` of a SIMD result (every lane 0), int literals in a Float64 array
# - `w.is_power_of_two()` in a `where` clause, a trait's Float64 comptime default
# - `Int8(x)` / `Float64(x)` of Intable / Floatable structs, float `abs`

from std.sys import has_accelerator


def get_size() -> Int:
    return 2 * 3


def twice(n: Int) -> Int:
    return n + n


def chunk[w: Int]() -> Int where w.is_power_of_two() else ("'w' must be a power of two"):
    return w


def zeros(out r: SIMD[DType.int32, 4]):
    r = {}


trait Tolerant:
    comptime tol: Float64 = 0.25

    def reading(self) -> Float64:
        ...

    def ok(self) -> Bool:
        return abs(self.reading()) <= Self.tol


@fieldwise_init
struct Probe(Tolerant):
    var r: Float64

    def reading(self) -> Float64:
        return self.r


@fieldwise_init
struct Seven(Floatable, Intable):
    var v: Int

    def __int__(self) -> Int:
        return self.v

    def __float__(self) -> Float64:
        return Float64(self.v)


def main():
    comptime vec = SIMD[DType.int64, 4]
    var v = vec(1, 2, 3, 4)
    print(v)
    var a = Array[Int, get_size()](fill=7)
    print(len(a), a.length)
    var b = Array[Int, twice(4)](fill=0)
    print(b.length)
    comptime if has_accelerator():
        print("accelerator")
    else:
        print("cpu")
    print(chunk[8](), zeros())
    var f: Array[Float64, 3] = [1, 2, 3]
    var g = Array[Float64, 2](fill=0)
    print(f[2], g[1])
    print(Probe(-0.2).ok(), Probe(0.5).ok())
    var s = Seven(300)
    print(Int8(s), UInt64(s), Float64(s), Int(s))
    var z: Float64 = -0.0
    print(abs(z), abs(Float32(-1.5)))
