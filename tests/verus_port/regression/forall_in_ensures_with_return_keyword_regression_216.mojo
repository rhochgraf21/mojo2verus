# verus-test: regression.rs::forall_in_ensures_with_return_keyword_regression_216
# verus-expect: ok
@spec
def f(a: nat) -> Bool:
    return True


@ensures(forall(nat, lambda i: f(i)))
def g() -> Bool:
    return True
