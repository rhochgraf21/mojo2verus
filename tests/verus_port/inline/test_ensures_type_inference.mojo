# verus-test: inline.rs::test_ensures_type_inference
# verus-expect: ok
# `#[verifier(inline)]` dropped (encoding hint).
@fieldwise_init
struct Foo(Copyable):
    var b: Bool


@spec
def get_b(foo: Foo) -> Bool:
    return foo.b


@ensures(get_b(result))
def test1() -> Foo:
    return Foo(b=True)
