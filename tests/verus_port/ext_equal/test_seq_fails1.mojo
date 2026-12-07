# verus-test: ext_equal.rs::test_seq_fails1
# verus-expect: fail 1
# `#[verifier::auto_ext_equal]` has no counterpart: Mojo spec `==` on List/Set/Dict is already
# extensional; `=~=` and `=~~=` are `==`. `Seq<u8>` parameters are `List[UInt8]` (Seq views in specs).
@proof
def test(s1: List[UInt8], s2: List[UInt8]):
    assume(len(s1) == 1)
    assume(s1[0] == s2[0])
    prove(s1 == s2)  # FAILS
