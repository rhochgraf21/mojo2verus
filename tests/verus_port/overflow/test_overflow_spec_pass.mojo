# verus-test: overflow.rs::test_overflow_spec_pass
# verus-expect: ok
# vstd `add(j, 2)` on u64 (truncating) -> `UInt64(j + 2)`.
def test(a: UInt64):
    var j = ghost(a)
    j = ghost(UInt64(j + 2))
    prove(j == UInt64(a + 2))
