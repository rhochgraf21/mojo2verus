# verus-test: basic.rs::test_decl_init_let_fail
# verus-expect: fail 2
def test1():
    var x: UInt64
    prove(x == 23)  # FAILS
    x = 23


def test2(a: Bool):
    var x: UInt64
    if a:
        x = 1
    else:
        x = 2
    prove(implies(a, x == 1))
    prove(False)  # FAILS
