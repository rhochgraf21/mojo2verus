# verus-test: regression.rs::reveal_proof_fn_issue_411
# verus-expect: reject
@proof
def foo() -> Bool:
    return True


@proof
def test():
    reveal(foo)
