# verus-test: consts.rs::arrays
# verus-expect: ok
# `const MyArray: [u32; 3]` -> `comptime MyArray: Array[UInt32, 3] = [1, 2, 3]`.
comptime MyArray: Array[UInt32, 3] = [1, 2, 3]


@proof
def test():
    prove(MyArray[2] == 3)


def exec_test():
    var x = materialize[MyArray]()[1]
    prove(x == 2)
