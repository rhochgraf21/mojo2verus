# verus-test: regression.rs::slice_of_tuple_issue1259
# verus-expect: ok
# `&[(u32, u32)]` is a List of tuples.
@requires(len(val) > 0)
def run(val: List[Tuple[UInt32, UInt32]]) -> UInt64:
    return UInt64(val[0][0]) + UInt64(val[0][1])
