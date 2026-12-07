# verus-test: generics.rs::const_generic
# verus-expect: fail 2
# `struct Array<A, const N: usize>([A; N])` (external_body) -> a Mojo struct with comptime parameters
# wrapping an `Array[A, N]`; the unused external_body `array_index` is omitted.
@fieldwise_init
struct Arr[A: Copyable & Deinitable, N: Int](Copyable):
    var data: Array[Self.A, Self.N]

    @spec
    def array_len(self) -> UInt:
        return Self.N


@spec
def f[A: Int]() -> int:
    return A


@spec
def g[A: Int]() -> int:
    return f[A]()


@proof
def h():
    var x = ghost(g[7]())
    prove(x == 7)


@proof
def h2():
    var x = ghost(g[7]())
    prove(x == 8)  # FAILS


def test_arr_len(arr: Arr[UInt8, 100]):
    prove(arr.array_len() == 100)


def test_arr_len2(arr: Arr[UInt8, 100]):
    prove(arr.array_len() == 101)  # FAILS
