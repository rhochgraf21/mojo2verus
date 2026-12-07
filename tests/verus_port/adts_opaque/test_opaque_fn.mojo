# verus-test: adts_opaque.rs::test_opaque_fn
# verus-expect: ok
# `#[verifier(opaque)] closed spec fn always(&self)` -> `@spec @opaque` method; `reveal(A::always)` ->
# `reveal(A.always)`.
@fieldwise_init
struct A(Copyable):
    @spec
    @opaque
    def always(self) -> Bool:
        return True


def main():
    var a = A()
    reveal(A.always)
    prove(a.always())
