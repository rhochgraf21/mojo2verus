# verus-test: inline.rs::default_impl_issue1407
# verus-expect: fail 2
# `#[verifier::inline]` dropped (encoding hint); `&T` arguments -> plain (borrowed) arguments.
trait Tr:
    @spec
    def foo(self) -> Bool:
        return True


@fieldwise_init
struct X(Tr):
    @spec
    def foo(self) -> Bool:
        return False


@spec
def foo_wrapper_inlined[T: Tr](t: T) -> Bool:
    return t.foo()


@proof
def test4():
    var x = X()
    prove(foo_wrapper_inlined(x))  # FAILS


@proof
def test5[T: Tr](t: T):
    prove(foo_wrapper_inlined(t))  # FAILS
