# verus-test: traits.rs::supported_1
# verus-expect: ok
trait T1:
    pass


trait T2:
    @staticmethod
    def f[A: T1](a: A):
        pass
