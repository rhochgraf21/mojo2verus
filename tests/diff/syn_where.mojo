# `where` clauses: checked per instantiation (`conforms_to(T, Trait)`, Bool expressions over value parameters), and
# overloads are selected by them, as in Mojo.
comptime LESS_THAN: Int32 = -1
comptime EQUAL: Int32 = 0
comptime GREATER_THAN: Int32 = 1


def compare[T: AnyType](x: T, y: T) -> Int32 where conforms_to(T, Comparable):
    if x < y:
        return LESS_THAN
    elif x > y:
        return GREATER_THAN
    else:
        return EQUAL


def lanes[n: Int](v: SIMD[DType.int32, n]) -> Int where (n == 2 or n == 4):
    return n


def kind[n: Int]() -> Int where n < 4:
    return 1


def kind[n: Int]() -> Int where n >= 4:
    return 2


def main():
    print(compare(5, 10), compare(7, 7), compare(String("Z"), String("A")))
    print(lanes[4](SIMD[DType.int32, 4](1, 2, 3, 4)), lanes[2](SIMD[DType.int32, 2](1, 2)))
    print(kind[2](), kind[8]())
