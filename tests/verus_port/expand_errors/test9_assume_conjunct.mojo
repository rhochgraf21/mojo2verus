# verus-test: expand_errors.rs::test9_assume_conjunct
# verus-expect: fail 1
# `--expand-errors` notes are not compared.
@spec
def p1(a: int) -> Bool:
    return a == 1


@spec
def p2(a: int) -> Bool:
    return a == 2


@spec
def p(a: int) -> Bool:
    return p1(a) and p2(a)


@proof
def test(a: int):
    assume(p1(a))
    prove(p(a))  # FAILS
