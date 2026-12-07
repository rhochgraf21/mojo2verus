# verus-test: arrays.rs::test_array_repeat
# verus-expect: fail 1
# `[a; N]` is `Array[T, N](fill=a)`; `T: Copy` is `T: Copyable & Deinitable` (Mojo requires both for an Array).
def test1():
    var x = Array[UInt8, 6](fill=11)
    prove(len(x) == 6)
    prove(x[0] == 11)
    prove(x[1] == 11)
    prove(x[2] == 11)
    prove(x[3] == 11)
    prove(x[4] == 11)
    prove(x[5] == 11)


def test2[T: Copyable & Deinitable](a: T):
    var x = Array[T, 3](fill=a)
    prove(len(x) == 3)
    prove(x[0] == a)
    prove(x[1] == a)
    prove(x[2] == a)


def test3[T: Copyable & Deinitable, N: Int](a: T, i: UInt):
    var x = Array[T, N](fill=a)
    prove(len(x) == N)

    assume(0 <= i and i < N)
    prove(x[i] == a)


@proof
def test4[T: Copyable & Deinitable, N: Int](a: T, i: UInt):
    var x = ghost(Array[T, N](fill=a))
    prove(len(x) == N)

    assume(0 <= i and i < N)
    prove(x[i] == a)


def test5():
    var x = Array[UInt8, 6](fill=11)
    prove(len(x) == 7)  # FAILS
