# verus-test: arrays.rs::test_array_to_slice
# verus-expect: ok
# Partial port: `&[u8]` is Mojo `Span[UInt8]`. test4 (a spec fn over `&[u8]` applied to an array
# reference) and test5 (`Box<[u8; N]>` to `Box<[u8]>`) are omitted: no Mojo counterpart of the coercions.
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
