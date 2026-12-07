# verus-test: regression.rs::slice_of_tuple_issue1259
# verus-expect: ok
# Span variant: `&[(u32, u32)]` is a `Span[Tuple[UInt32, UInt32], _]`.
@requires(len(val) > 0)
def run(val: Span[Tuple[UInt32, UInt32], _]) -> UInt64:
    return UInt64(val[0][0]) + UInt64(val[0][1])
