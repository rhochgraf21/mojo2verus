# verus-test: regression.rs::test_verifier_truncate_allowed_on_cast
# verus-expect: ok
# `#[verifier(truncate)] (a as u8)` is Mojo's truncating `UInt8(a)` cast.
def test(a: UInt64) -> UInt8:
    return UInt8(a)
