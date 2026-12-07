# verus-test: arrays.rs::test_slice_ref_equals_array
# verus-expect: ok
# `left: &[u8]` is a `Span[UInt8, _]`, `right: [u8; N]` an `Array[UInt8, N]`; Rust's cross-type
# `&[u8] == [u8; N]` is Mojo's `Span == Span` with the array implicitly converted to a Span;
# `left@ =~= right@` is spec `==` of the Seq views.
@ensures(result == (left == right))
def check[N: Int](left: Span[UInt8, _], right: Array[UInt8, N]) -> Bool:
    return left == right
