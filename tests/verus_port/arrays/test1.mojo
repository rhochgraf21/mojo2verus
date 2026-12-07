# verus-test: arrays.rs::test1
# verus-expect: fail 3
# `array_index_get(&ar, i)` is `ar[i]`; `let mut ar = ar` (a copy) is `var ar2 = ar.copy()`
# (Mojo arguments are immutable and cannot be shadowed).
@requires(ar[1] == 19)
def test(ar: Array[UInt8, 20]):
    var x = ar[1]
    prove(x == 19)


def test2(ar: Array[UInt8, 20]):
    var y = ar[20]  # FAILS


def test3(ar: Array[UInt8, 20]):
    prove(len(ar) == 20)


def test4(ar: Array[UInt8, 20]):
    prove(len(ar) == 21)  # FAILS


def test5[N: Int](ar: Array[UInt8, N]):
    prove(len(ar) == N)


def test6(ar: Array[UInt8, 20]):
    var ar2 = ar.copy()
    ar2[7] = 50
    prove(ar2[7] == 50)


@requires(ar[1] == 19)
def test7(ar: Array[UInt8, 20]):
    var x = ar[1]
    prove(x == 19)


def test8(ar: Array[UInt8, 20]):
    var y = ar[20]  # FAILS


@fieldwise_init
struct S(Copyable):
    var ar: Array[UInt, 4]


def test9(mut s: S):
    var ar = s.ar.copy()
    ar[0] = 42
    prove(ar[0] == 42)


def test10():
    var ar = [0, 0]
    prove(ar[0] == 0)
    ar[0] = 42
    prove(ar[0] == 42)
    prove(ar[1] == 0)
