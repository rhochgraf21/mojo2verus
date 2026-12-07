# verus-test: regression.rs::reveal_exec_fn_issue_411
# verus-expect: reject
def foo() -> Bool:
    return True


@proof
def test():
    reveal(foo)
