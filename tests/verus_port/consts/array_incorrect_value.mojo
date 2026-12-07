# verus-test: consts.rs::array_incorrect_value
# verus-expect: fail 1
comptime MyArray: Array[UInt32, 3] = [1, 2, 3]


@proof
def test():
    prove(MyArray[1] == 42)  # FAILS
