# verus-test: arrays.rs::array_equals_slice_uses_view
# verus-expect: ok
# `left: &[u8; 11]` is an `Array[UInt8, 11]`, `right: &[u8]` a `Span[UInt8, _]`; the explicit
# `<[u8; 11] as PartialEq<[u8]>>::eq(left, right)` is `Span(left).__eq__(right)` (Mojo's `Array.__eq__`
# only takes another Array).
@ensures(result == (left == right))
def check(left: Array[UInt8, 11], right: Span[UInt8, _]) -> Bool:
    return Span(left).__eq__(right)
