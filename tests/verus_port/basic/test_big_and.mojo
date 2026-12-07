# verus-test: basic.rs::test_big_and
# verus-expect: ok
# `&&&` prefix-and syntax -> `and`.
@proof
def test():
    prove(True and True)
