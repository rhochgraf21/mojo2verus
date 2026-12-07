# verus-test: refs.rs::test_mut_ref_typing_invariant
# verus-expect: ok
def add1(mut a: UInt64):
    prove(a >= 0)
