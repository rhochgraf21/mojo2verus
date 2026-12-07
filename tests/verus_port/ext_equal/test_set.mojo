# verus-test: ext_equal.rs::test_set
# verus-expect: ok
# `#[verifier::auto_ext_equal]` has no counterpart: Mojo spec `==` on List/Set/Dict is already
# extensional; `=~=` and `=~~=` are `==`. `Seq<u8>` parameters are `List[UInt8]` (Seq views in specs).
# `Set<u8>` is `Set[UInt8]` (a vstd Set in specs); `s.contains(i)` is `i in s`.
@proof
def test(s1: Set[UInt8], s2: Set[UInt8]):
    assume(forall(UInt8, lambda i: implies(1 <= i, not (i in s1))))
    assume(forall(UInt8, lambda i: implies(1 <= i, not (i in s2))))
    assume(UInt8(0) in s1)
    assume(UInt8(0) in s2)
    prove(s1 == s2)
