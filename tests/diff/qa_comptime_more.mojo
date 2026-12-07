# check-flags: --wrapping
# More compile-time forms:
# - a generic function type as a parameter kind (`F: Kernel`), bound to a generic function and instantiated
#   where it is called (`F[4](x)`)
# - `comptime match` over values with tuple, binding and wildcard patterns and guards
# - FloatLiteral expressions compared exactly (`0.1 + 0.2 == 0.3` is True), Float64 values in IEEE arithmetic
# - `type_of(x)` as an annotation and as a constructor, `Self.dtype` in a `where` clause
# - `size_of[T, CompilationTarget.current()]` and `simd_width_of` (the host's, at run time)
from std.sys.info import size_of, simd_width_of, CompilationTarget


comptime Kernel = def[w: Int](Int) thin -> Int where w > 0 else ("'w' must be positive")


def times[w: Int](x: Int) -> Int where w > 0 else "'w' must be positive":
    return x * w


def apply[F: Kernel](x: Int) -> Int:
    return F[4](x)


def tile_path[m: Int, n: Int]() -> String:
    comptime match (m, n):
        case (16, 16):
            return "tuned 16x16"
        case (mt, nt) if mt * nt <= 256:
            return String(t"small {mt}x{nt}")
        case _:
            return "generic"


@fieldwise_init
struct Values[dtype: DType]:
    var a: Scalar[Self.dtype]
    var b: Scalar[Self.dtype]

    def total(self) -> Int where Self.dtype.is_integral():
        return Int(self.a) + Int(self.b)


def main():
    print(apply[times](3), tile_path[16, 16](), tile_path[8, 4](), tile_path[64, 64]())
    comptime c = 0.1 + 0.2
    var a = 0.1
    print(c == 0.3, a + 0.2 == 0.3)
    var x = 5
    var y: type_of(x) = x + 5
    var z = type_of(x)()
    print(y, z, Values[DType.int32](3, 4).total())
    comptime host = CompilationTarget.current()
    print(size_of[Int64, host](), simd_width_of[DType.float32, host]() == simd_width_of[DType.float32]())
