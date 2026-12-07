# verus-test: opaque_reveal.rs::struct_fn_free_fn_2
# verus-expect: ok
# `reveal(A::afunction)` (an opaque spec method) is `reveal(A.afunction)`.
@fieldwise_init
struct A[T: Copyable & Deinitable](Copyable):
    var t: Self.T

    @spec
    @opaque
    def afunction(self) -> Bool:
        return True


def aproof(a: A[UInt64]):
    reveal(A.afunction)
    prove(a.afunction())
