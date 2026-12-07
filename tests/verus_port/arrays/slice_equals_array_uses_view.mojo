# verus-test: arrays.rs::slice_equals_array_uses_view
# verus-expect: ok
# `left: &[u8]` is a `Span[UInt8, _]`, `right: &[u8; 11]` an `Array[UInt8, 11]`; the explicit
# `<[u8] as PartialEq<[u8; 11]>>::eq(left, right)` is the explicit `left.__eq__(Span(right))`.
@ensures(result == (left == right))
def check(left: Span[UInt8, _], right: Array[UInt8, 11]) -> Bool:
    return left.__eq__(Span(right))
