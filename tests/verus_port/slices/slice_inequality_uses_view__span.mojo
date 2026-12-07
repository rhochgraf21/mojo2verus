# verus-test: slices.rs::slice_inequality_uses_view
# verus-expect: ok
# Span variant: `&[u8]` is a `Span[UInt8, _]` argument; exec `!=` on spans; `!(left@ =~= right@)` is
# `not (left == right)`.
@ensures(result == (not (left == right)))
def check(left: Span[UInt8, _], right: Span[UInt8, _]) -> Bool:
    return left != right
