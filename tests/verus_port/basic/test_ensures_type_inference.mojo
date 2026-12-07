# verus-test: basic.rs::test_ensures_type_inference
# verus-expect: ok
@fieldwise_init
struct Foo(Copyable, Movable):
    var b: Bool


@spec
def get_b(foo: Foo) -> Bool:
    return foo.b


@ensures(get_b(result))
def test1() -> Foo:
    return Foo(True)
