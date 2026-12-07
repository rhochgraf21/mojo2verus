# verus-test: assert_by_compute.rs::type_args_issue1446
# verus-expect: fail 1
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
trait Tr:
    @staticmethod
    @spec
    def foo() -> Bool:
        ...


@spec
def hello[A: Tr, B: Tr]() -> Bool:
    return A.foo()


@proof
@requires(A.foo())
def test[A: Tr, B: Tr]():
    prove(hello[B, A](), by=compute)  # FAILS
    prove(B.foo())
