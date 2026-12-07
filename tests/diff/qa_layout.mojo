# std.sys size_of / align_of: C layout (fields in order with padding), `@align(n)` raises but never lowers the
# alignment, an empty struct is (0, 1), SIMD vectors are aligned to their size, String and List are (24, 8).

from std.sys import align_of, size_of

struct A:
    var a: Int8
    var b: Int64
    var c: Int16

@align(32)
struct B:
    var x: Int8

@align(1)
struct C:
    var x: Int64

struct D:
    var b: B
    var y: Bool

struct E:
    pass

def main():
    print(size_of[Int](), align_of[Int](), size_of[Bool](), align_of[Bool](), size_of[Float32](), size_of[UInt16]())
    print(size_of[A](), align_of[A](), size_of[B](), align_of[B](), size_of[C](), align_of[C]())
    print(size_of[D](), align_of[D](), size_of[E](), align_of[E]())
    print(size_of[SIMD[DType.int32, 4]](), align_of[SIMD[DType.int32, 4]](), size_of[SIMD[DType.int8, 2]](), align_of[SIMD[DType.float64, 8]]())
    print(size_of[String](), align_of[String](), size_of[List[Int]](), size_of[Optional[Int]](), align_of[Array[Int8, 3]](), size_of[Array[Int8, 3]]())
