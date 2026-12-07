# verus-test: std.rs::assert_eq_ok
# verus-expect: ok
@requires(x < 10 and len(v) == 2)
def test(x: UInt64, v: List[UInt8]):
    assert x + 0 == x
    assert x != x + 1
    assert len(v) == 2, "len is 2"
