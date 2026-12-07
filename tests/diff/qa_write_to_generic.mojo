# `write_to[W: Writer](self, mut writer: W)` is the same method as `write_to(self, mut writer: Some[Writer])`.
# The generic form was once missed, and printing used the default Writable text (`MyInt(value=42)`) instead of
# the struct's own (`42`): a divergence. Struct comptime members through types and instances are here too.

@fieldwise_init
struct MyInt(Copyable, Writable):
    var value: Int

    def write_to[W: Writer](self, mut writer: W):
        writer.write("<", self.value, ">")


@fieldwise_init
struct Matrix2D[dtype: DType, w: Int, h: Int]:
    comptime cells = Self.w * Self.h


@fieldwise_init
struct CompTest[dtype: DType]:
    comptime default_size = 4
    comptime DefaultMatrixType = Matrix2D[Self.dtype, Self.default_size, Self.default_size]
    comptime SquareMatrixType[size: Int] = Matrix2D[Self.dtype, size, size]


def main():
    print(MyInt(42), String(MyInt(7)))
    print(CompTest[.int32].default_size, CompTest[.int32]().default_size)
    var d: CompTest[.int32].DefaultMatrixType = Matrix2D[DType.int32, 4, 4]()
    var q: CompTest[.int32].SquareMatrixType[3] = Matrix2D[DType.int32, 3, 3]()
    print(d.cells, q.cells)
