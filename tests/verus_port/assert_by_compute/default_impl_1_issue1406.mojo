# verus-test: assert_by_compute.rs::default_impl_1_issue1406
# verus-expect: fail 1
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `&T` arguments -> borrowed arguments.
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
def foo_wrapper[T: Tr](t: T) -> Bool:
    return t.foo()


@proof
def test2():
    var x = X()
    prove(foo_wrapper(x), by=compute)  # FAILS
