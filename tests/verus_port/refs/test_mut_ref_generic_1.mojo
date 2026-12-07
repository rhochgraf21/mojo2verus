# verus-test: refs.rs::test_mut_ref_generic_1
# verus-expect: ok
@ensures(old(a) == a)
def add1[A: Copyable & Movable](mut a: A):
    pass


def caller():
    var a: Int = 2
    add1(a)
    prove(a == 2)
