# verus-test: assert_by_compute.rs::tuples
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
def mk_tuple() -> Tuple[UInt32, UInt32, UInt64, Bool]:
    return (UInt32(42), UInt32(330), UInt64(0x1_0000_0000), False)


def test():
    prove(mk_tuple()[0] == 42, by=compute_only)
    prove(mk_tuple()[1] == 330, by=compute_only)
    prove(mk_tuple()[2] - 0xFFFF_FFFF == 1, by=compute_only)
    prove(not mk_tuple()[3], by=compute_only)
