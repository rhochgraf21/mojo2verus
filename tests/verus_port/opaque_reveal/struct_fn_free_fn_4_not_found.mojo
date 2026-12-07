# verus-test: opaque_reveal.rs::struct_fn_free_fn_4_not_found
# verus-expect: reject
@fieldwise_init
struct A[T: Copyable & Deinitable](Copyable):
    var t: Self.T

    @spec
    @opaque
    def afunction(self) -> Bool:
        return True


def aproof(a: A[UInt64]):
    reveal(A.wrong)
    prove(a.afunction())
