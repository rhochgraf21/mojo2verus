# verus-test: quantifiers.rs::test4_fails
# verus-expect: fail 1
@spec
def tr1(i: int) -> Bool:
    return True


@spec
def tr2(i: int) -> Bool:
    return True


@proof
def test1():
    prove(tr1(300))
    prove(exists(nat, lambda i: i >= 0 and tr1(i) and trigger(tr2(i))))  # FAILS
