# verus-test: quantifiers.rs::test1g
# verus-expect: ok
# `spec fn tr<A>(a: A)` is a generic spec function; `tr::<nat>(300)` is `tr[nat](300)`.
@spec
def tr[A: Copyable & Deinitable](a: A) -> Bool:
    return True


@proof
def test1():
    prove(tr[nat](300))
    prove(exists(nat, lambda i: i >= 0 and tr(i)))
