# `v.slice[n, offset=k]()` (lanes k..k+n-1), `s[0] = v` on a scalar (a one-lane SIMD; another index is an
# obligation), `Span.swap_elements(a, b)` (raises "index out of bounds (length: .., a: .., b: ..)" on an out-of-range
# index).

def main() raises:
    var m = SIMD[DType.int32, 4](1, 3, 5, 7)
    print(m.slice[2](), m.slice[2, offset=2]())
    var s = Scalar[DType.int32](5)
    s[0] = 9
    print(s)
    var l: List[UInt8] = [1, 2, 3, 4]
    var sp = Span(l)
    sp.swap_elements(0, 3)
    print(l[0], l[3])
    try:
        sp.swap_elements(0, 9)
    except e:
        print("err:", e)
