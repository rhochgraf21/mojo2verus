# verus-test: traits.rs::test_default13
# verus-expect: ok
trait T1:
    @staticmethod
    @proof
    def f():
        ...


@proof
def m[A: T1]():
    use_lemma(A.f())


trait T2(T1):
    @staticmethod
    @proof
    def g():
        use_lemma(m[Self]())
