# verus-test: refs.rs::test_mut_ref_forward
# verus-expect: ok
@ensures(a == old(a) // 2)
def div2(mut a: UInt64):
    a = a // 2


@ensures(b == old(b) // 2)
def test(mut b: UInt64):
    div2(b)
