# verus-test: basic.rs::test_big_and_fail
# verus-expect: fail 1
# `&&&` prefix-and syntax -> `and`.
@proof
def test():
    prove(True and False)  # FAILS
