# verus-test: quantifiers.rs::test1_fails
# verus-expect: fail 1
@spec
def tr(i: int) -> Bool:
    return True


@proof
def test1():
    prove(exists(nat, lambda i: i >= 0 and tr(i)))  # FAILS
