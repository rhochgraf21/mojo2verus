# verus-test: operators.rs::test_operator_not_implemented
# verus-expect: reject
@fieldwise_init
struct S(Copyable, Movable):
    pass


def test():
    var s1 = S()
    if s1 == s1:
        pass
