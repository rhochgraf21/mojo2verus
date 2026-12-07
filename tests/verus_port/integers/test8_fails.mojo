# verus-test: integers.rs::test8_fails
# verus-expect: ok
# vstd `add(u, 1)` on u64 -> `UInt64(u + 1)`.
@proof
def typing(u: UInt64, i: int, n: nat):
    var b1 = ghost(UInt64(u + 1) <= i)  # comparison allowed between differing integer types
