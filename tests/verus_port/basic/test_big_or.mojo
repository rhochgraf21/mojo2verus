# verus-test: basic.rs::test_big_or
# verus-expect: ok
# `|||` prefix-or syntax -> `or`.
@proof
def test():
    prove(True or False)
