# verus-test: arrays.rs::array_equals_slice_ref
# verus-expect: ok
# `left: [u8; N]` is an `Array[UInt8, N]`, `right: &[u8]` a `Span[UInt8, _]`; Mojo's `Array.__eq__` only
# takes another Array, so Rust's cross-type `[u8; N] == &[u8]` is `Span(left) == right`;
# `left@ =~= right@` is spec `==` of the Seq views.
@ensures(result == (left == right))
def check[N: Int](left: Array[UInt8, N], right: Span[UInt8, _]) -> Bool:
    return Span(left) == right
