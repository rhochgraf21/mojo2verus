# verus-test: closures.rs::test1_fails4
# verus-expect: fail 1
@proof
def testfun1():
    var f = ghost(lambda (x: int) -> int: x + 1)
    prove(f(10) == 11)
    prove(f(20) == 22)  # FAILS
