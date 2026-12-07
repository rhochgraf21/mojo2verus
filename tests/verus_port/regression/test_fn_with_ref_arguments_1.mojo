# verus-test: regression.rs::test_fn_with_ref_arguments_1
# verus-expect: ok
@fieldwise_init
struct X(Copyable):
    var v: UInt64


@requires(f.requires(x))
def test(f: Some[def(X) -> Bool], x: X) -> Bool:
    return f(x)
