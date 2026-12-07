# verus-test: loops.rs::loop_via_subrange
# verus-expect: ok
@requires(lo <= hi)
@requires(hi <= len(src))
@requires(hi <= len(dst))
@ensures(src[lo:hi] == dst[lo:hi])
def test_subrange(src: List[UInt32], mut dst: List[UInt32], lo: UInt, hi: UInt):
    for n in range(lo, hi):
        invariant(lo <= hi)
        invariant(hi <= len(src))
        invariant(hi <= len(dst))
        invariant(src[lo:n] == dst[lo:n])
        dst[n] = src[n]
