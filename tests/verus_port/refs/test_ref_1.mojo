# verus-test: refs.rs::test_ref_1
# verus-expect: ok
# `p: &u64` -> `ref p: UInt64` (by-reference argument); `let b: &u64 = p` is `ref b = p`.
@requires(p == 12)
def test_ref_1(ref p: UInt64):
    ref b = p
    prove(b == 12)
