# verus-test: generics.rs::test_generic_trait_method_impl
# verus-expect: ok
trait T:
    """A trait with a generic spec method."""

    pass  # keeps the body non-empty once the spec method is erased

    @spec
    @staticmethod
    def f[P: AnyType]() -> Bool:
        ...


struct S(T):
    """Implements `f` with a body."""

    pass  # keeps the body non-empty once the spec method is erased

    @spec
    @staticmethod
    def f[P: AnyType]() -> Bool:
        return False
