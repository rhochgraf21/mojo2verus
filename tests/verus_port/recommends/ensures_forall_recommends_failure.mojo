# verus-test: recommends.rs::ensures_forall_recommends_failure
# verus-expect: fail 1
@spec
@recommends(0 <= i and i < 5)
def foo(i: int) -> Bool:
    return i + 3 == 20


@proof
@ensures(forall(Int, lambda i: implies(0 <= i and i < 20, foo(i))))  # FAILS
def some_proof():
    pass
