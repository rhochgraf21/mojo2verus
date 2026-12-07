# verus-test: refs.rs::test_mut_ref_old_trigger
# verus-expect: ok
@requires(forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] < 10)))
def add1(mut v: List[UInt64]):
    pass


@requires(forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] < 5)))
def test(var v: List[UInt64]):
    var v1 = v^
    add1(v1)
