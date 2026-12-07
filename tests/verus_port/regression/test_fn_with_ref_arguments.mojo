# verus-test: regression.rs::test_fn_with_ref_arguments
# verus-expect: ok
@fieldwise_init
struct X(Copyable):
    var v: UInt64


@fieldwise_init
struct Y(Copyable):
    var w: UInt64


@requires(f.requires(x, y))
def test(f: Some[def(X, Y) -> Bool], x: X, y: Y) -> Bool:
    return f(x, y)
