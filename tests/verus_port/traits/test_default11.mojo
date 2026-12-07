# verus-test: traits.rs::test_default11
# verus-expect: reject
# `impl T for bool`: Mojo cannot add conformances to Bool; a struct B stands for bool.
trait T:
    @staticmethod
    @proof
    def f():
        ...

    @staticmethod
    @proof
    def g():
        pass


@proof
def h():
    use_lemma(B.f())


@fieldwise_init
struct B(T):
    @staticmethod
    @proof
    def f():
        use_lemma(h())
