# verus-test: arrays.rs::slice_ref_equals_array_ref_uses_view
# verus-expect: ok
# `left: &[u8]` is a `Span[UInt8, _]`, `right: &[u8; 11]` an `Array[UInt8, 11]`; `left == right` is
# Mojo's `Span == Span` with the array implicitly converted.
@ensures(result == (left == right))
def check(left: Span[UInt8, _], right: Array[UInt8, 11]) -> Bool:
    return left == right
