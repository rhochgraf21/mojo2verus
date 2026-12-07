# verus-test: slices.rs::slice_inequality_uses_view
# verus-expect: ok
# `&[u8]` is a `List[UInt8]` argument; exec `!=` on lists; `!(left@ =~= right@)` is `not (left == right)`.
@ensures(result == (not (left == right)))
def check(left: List[UInt8], right: List[UInt8]) -> Bool:
    return left != right
