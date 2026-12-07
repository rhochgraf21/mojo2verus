# verus-test: ext_equal.rs::test_map
# verus-expect: ok
# `#[verifier::auto_ext_equal]` has no counterpart: Mojo spec `==` on List/Set/Dict is already
# extensional; `=~=` and `=~~=` are `==`. `Seq<u8>` parameters are `List[UInt8]` (Seq views in specs).
# `Map<u8, bool>` is `Dict[UInt8, Bool]` (a vstd Map in specs); `m.dom().contains(i)` is `i in m`.
@proof
def test(m1: Dict[UInt8, Bool], m2: Dict[UInt8, Bool]):
    assume(forall(UInt8, lambda i: implies(1 <= i, not (i in m1))))
    assume(forall(UInt8, lambda i: implies(1 <= i, not (i in m2))))
    assume(UInt8(0) in m1)
    assume(UInt8(0) in m2)
    assume(m1[0] == m2[0])
    prove(m1 == m2)
