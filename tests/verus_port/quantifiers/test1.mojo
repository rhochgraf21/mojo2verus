# verus-test: quantifiers.rs::test1
# verus-expect: ok
# `exists|i| ...` (inferred binder type int) is `exists(Int, ...)`.
@spec
def tr(i: int) -> Bool:
    return True


@proof
def test1():
    prove(tr(300))
    prove(exists(nat, lambda i: i >= 0 and tr(i)))


@proof
def test1_inference():
    prove(tr(300))
    prove(exists(Int, lambda i: 0 <= i and tr(i)))
