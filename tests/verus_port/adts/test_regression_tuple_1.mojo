# verus-test: adts.rs::test_regression_tuple_1
# verus-expect: ok
# Tuple struct `B(bool)` -> a struct with one field `f0`.
@fieldwise_init
struct B(Copyable):
    var f0: Bool


def test1(b: B):
    var z = b.f0
