# verus-test: refs.rs::test_regression_115_mut_ref_eval_order
# verus-expect: fail 1
# Struct update `Foo { a: e, ..same_foo(foo) }`: the field expression is evaluated first, then the base
# (once), as in Rust.
@fieldwise_init
struct Foo(Copyable, Movable):
    var a: UInt64
    var b: Bool
    var c: Bool


@ensures(x == 1 and result == 1)
def do_mut(mut x: UInt64) -> UInt64:
    x = 1
    return 1


@ensures(result == foo)
def same_foo(foo: Foo) -> Foo:
    return foo.copy()


def test():
    var foo = Foo(a=0, b=False, c=False)
    var x: UInt64 = 5
    var a = do_mut(x) + (x * 2)  # should evaluate to 1 + 1 * 2 = 3
    var base = same_foo(foo)
    var bar = Foo(a=a, b=base.b, c=base.c)
    prove(bar.a == 3)
    prove(bar.a == 11)  # FAILS
