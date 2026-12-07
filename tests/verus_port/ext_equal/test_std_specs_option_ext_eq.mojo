# verus-test: ext_equal.rs::test_std_specs_option_ext_eq
# verus-expect: ok
# `#[verifier::auto_ext_equal]` has no counterpart: Mojo spec `==` on List/Set/Dict is already
# extensional; `=~=` and `=~~=` are `==`. `Seq<u8>` parameters are `List[UInt8]` (Seq views in specs).
# `Option<Seq<int>>` is `Optional[List[Int]]`; `a->0` is `a.value()`.
@proof
@requires((a is not None) == (b is not None))
@requires(implies(a is not None, len(a.value()) == 2 and len(b.value()) == 2 and a.value()[0] == 0 and b.value()[0] == 0 and a.value()[1] == 1 and b.value()[1] == 1))
def test(a: Optional[List[Int]], b: Optional[List[Int]]):
    prove(a == b)
