# verus-test: traits.rs::test_default7
# verus-expect: fail 1
trait T:
    @staticmethod
    @proof
    def f():
        prove(False)  # FAILS


@fieldwise_init
struct S1(T):
    pass


@fieldwise_init
struct S2(T):
    pass


@proof
def test():
    use_lemma(S1.f())
    use_lemma(S2.f())
