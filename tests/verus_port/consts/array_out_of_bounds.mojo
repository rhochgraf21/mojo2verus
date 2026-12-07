# verus-test: consts.rs::array_out_of_bounds
# verus-expect: fail 1
comptime MyArray: Array[UInt32, 3] = [1, 2, 3]


@proof
def test():
    prove(MyArray[5] == 3)  # FAILS
