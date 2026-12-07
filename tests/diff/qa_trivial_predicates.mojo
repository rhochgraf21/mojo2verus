# `IsTriviallyCopyable[T]`, `IsTriviallyMovable[T]`, `IsTriviallyDeinitable[T]` (std.traits): compile-time Bools,
# with Mojo's observed answers. A struct with a custom copy or move initializer (here `C`, `M`) is translated
# only as a declaration: its triviality can be queried, its values cannot be used.
from std.traits import IsTriviallyCopyable, IsTriviallyDeinitable, IsTriviallyMovable


@fieldwise_init
struct P(Copyable, Movable):
    var x: Int
    var y: Bool


@fieldwise_init
struct Q(Copyable, Movable):
    var s: String


@fieldwise_init
struct R(Copyable, Movable):
    var x: Int

    def __deinit__(deinit self):
        pass


@fieldwise_init
struct C(Copyable, Movable):
    var x: Int

    def __init__(out self, *, copy: Self):  # even a fieldwise body makes copies non-trivial
        self.x = copy.x


@fieldwise_init
struct M(Movable):
    var x: Int

    def __init__(out self, *, deinit move: Self):
        self.x = move.x


@fieldwise_init
struct NC(Movable):
    var x: Int


@fieldwise_init
struct Inner(Copyable, Movable):
    var p: P
    var name: StaticString


def main():
    print(IsTriviallyCopyable[Int], IsTriviallyMovable[Float64], IsTriviallyDeinitable[SIMD[DType.int32, 4]])
    print(IsTriviallyCopyable[String], IsTriviallyMovable[String], IsTriviallyDeinitable[List[Int]])
    print(IsTriviallyCopyable[P], IsTriviallyCopyable[Q], IsTriviallyMovable[Q], IsTriviallyDeinitable[Q])
    print(IsTriviallyCopyable[R], IsTriviallyDeinitable[R], IsTriviallyCopyable[C], IsTriviallyMovable[C])
    print(IsTriviallyCopyable[M], IsTriviallyMovable[M], IsTriviallyDeinitable[M], IsTriviallyCopyable[NC])
    print(IsTriviallyCopyable[Inner], IsTriviallyDeinitable[Inner], IsTriviallyCopyable[Optional[Int]])
    comptime assert IsTriviallyCopyable[Array[Int, 3]]
    comptime if IsTriviallyDeinitable[Dict[Int, Int]]:
        print("trivial")
    else:
        print("not trivial")
