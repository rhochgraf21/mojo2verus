# verus-test: overflow.rs::test_overflow_spec_fails_2
# verus-expect: fail 1
# vstd `add(j, 2)` on u64 (truncating) -> `UInt64(j + 2)`.
def test(a: UInt64):
    var j = ghost(a)
    j = ghost(UInt64(j + 2))
    j = ghost(UInt64(j + 2))
    prove(j == a + 4)  # FAILS
