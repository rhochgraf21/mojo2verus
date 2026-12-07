# verus-test: refs.rs::test_mut_ref_arg_exec
# verus-expect: ok
@requires(a < 10)
@ensures(a == old(a) + 1)
def add1(mut a: UInt64):
    a = a + 1


def caller():
    var a: UInt64 = 2
    add1(a)
    prove(a == 3)
