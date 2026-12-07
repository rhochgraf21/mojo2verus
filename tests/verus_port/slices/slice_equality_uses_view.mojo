# verus-test: slices.rs::slice_equality_uses_view
# verus-expect: ok
# `&[u8]` is a `List[UInt8]` argument; exec `==` on lists; `left@ =~= right@` is spec `==`.
@ensures(result == (left == right))
def check(left: List[UInt8], right: List[UInt8]) -> Bool:
    return left == right
