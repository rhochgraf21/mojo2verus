# verus-test: quantifiers.rs::test3g
# verus-expect: ok
@spec
def tr1[A: Copyable & Deinitable](a: A) -> Bool:
    return True


@spec
def tr2[A: Copyable & Deinitable](a: A) -> Bool:
    return True


@proof
def test1():
    prove(tr2[nat](300))
    prove(exists(nat, lambda i: i >= 0 and tr1(i) and tr2(i)))
