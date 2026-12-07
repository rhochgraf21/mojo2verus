# verus-test: arrays.rs::test_array_to_slice
# verus-expect: ok
# Fuller port than test_array_to_slice.mojo: `&[u8]` is `Span[UInt8, _]`; the coercion
# `let sl: &[u8] = ar` is `Span(ar)`; test4's `spec fn len_of_slice(ar: &[u8])` takes a `Span` and is
# applied to the array (implicitly converted, as Rust coerces `&[u8; N]`). test5 (`Box<[u8; N]>` to
# `Box<[u8]>`) is omitted: Mojo has no unsized boxes.
def test1(ar: Array[UInt8, 3]):
    var sl = Span(ar)
    prove(len(sl) == 3)


def test2():
    var ar: Array[UInt8, 3] = [4, 5, 6]
    var sl = Span(ar)
    prove(len(sl) == 3)
    prove(sl[1] == 5)


def test3[N: Int](ar: Array[UInt8, N]):
    var sl = Span(ar)
    prove(len(sl) == N)


@spec
def len_of_slice(ar: Span[UInt8, _]) -> int:
    return len(ar)


def test4[N: Int](ar: Array[UInt8, N]):
    prove(len_of_slice(ar) == len(ar))
