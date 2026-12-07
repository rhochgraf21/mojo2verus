# verus-test: ext_equal.rs::test_seq_not_deep
# verus-expect: ok
# `#[verifier::auto_ext_equal]` has no counterpart: Mojo spec `==` on List/Set/Dict is already
# extensional; `=~=` and `=~~=` are `==`. `Seq<u8>` parameters are `List[UInt8]` (Seq views in specs).
@proof
def test(s1: List[List[UInt8]], s2: List[List[UInt8]]):
    assume(len(s1) == 1)
    assume(len(s2) == 1)
    assume(len(s1[0]) == 1)
    assume(len(s2[0]) == 1)
    assume(s1[0][0] == s2[0][0])
    prove(s1[0] == s2[0])
    prove(s1 == s2)
