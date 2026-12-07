# verus-test: opaque_reveal.rs::struct_fn_free_fn_3_incorrect_type
# verus-expect: ok
# `reveal(A::<usize>::afunction)` is `reveal(A[UInt].afunction)` (Verus ignores the type argument, with a warning).
@fieldwise_init
struct A[T: Copyable & Deinitable](Copyable):
    var t: Self.T

    @spec
    @opaque
    def afunction(self) -> Bool:
        return True


def aproof(a: A[UInt64]):
    reveal(A[UInt].afunction)
    prove(a.afunction())
