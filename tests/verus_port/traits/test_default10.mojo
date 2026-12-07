# verus-test: traits.rs::test_default10
# verus-expect: ok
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
    use_lemma(B.g())


@fieldwise_init
struct B(T):
    @staticmethod
    @proof
    def f():
        use_lemma(h())
