# verus-test: vec.rs::test_vec_as_ref
# verus-expect: fail 1
# `v.as_ref()` (`&[u8]`) is `Span(v)`; `s@ == v@` is stated element-wise.
def test(v: List[UInt8]):
    var s = Span(v)
    prove(len(s) == len(v) and forall(Int, lambda i: implies(0 <= i and i < len(v), s[i] == v[i])))
    prove(len(s) == 0)  # FAILS
