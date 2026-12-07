# verus-test: arrays.rs::test_array_literals
# verus-expect: fail 4
# `x.view()[i]` is `x[i]` (specs see an Array as its Seq view); `a@.contains(v)` is `v in a`;
# `a1 != a2` and `a1@ != a2@` are the same Mojo spec.
# Generic `T` (moved into the array in Rust) is `T: Copyable & Deinitable` with `.copy()` (Mojo requires both).
def test1():
    var x: Array[UInt8, 6] = [11, 12, 13, 14, 15, 16]
    prove(len(x) == 6)
    prove(x[0] == 11)
    prove(x[1] == 12)
    prove(x[2] == 13)
    prove(x[3] == 14)
    prove(x[4] == 15)
    prove(x[5] == 16)


def test2[T: Copyable & Deinitable](a: T, b: T, c: T):
    var x: Array[T, 3] = [a.copy(), b.copy(), c.copy()]
    prove(len(x) == 3)
    prove(x[0] == a)
    prove(x[1] == b)
    prove(x[2] == c)


def test3():
    var x: Array[UInt8, 6] = [11, 12, 13, 14, 15, 16]
    prove(len(x) == 6)
    prove(x[0] == 12)  # FAILS


def test4():
    var a1: Array[UInt8, 3] = [10, 20, 30]
    var a2: Array[UInt8, 3] = [10, 20, 40]
    prove(a1 != a2)
    prove(a1 != a2)
    prove(30 in a1)
    prove(30 in a2)  # FAILS


@proof
def test5():
    var s1 = ghost([10, 20, 30])
    var s2 = ghost([10, 20, 40])
    prove(s1 != s2)
    prove(s1 == s2)  # FAILS


@proof
def test6():
    var s = ghost([10, 20, 30])
    prove(30 in s)
    prove(40 in s)  # FAILS
