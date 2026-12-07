# verus-test: exec_closures.rs::closure_local_fn
# verus-expect: ok
def foo():
    @ensures(result == 42)
    def x() -> UInt64:
        @ensures(result == 42)
        def f() -> UInt64:
            return 42

        var z = f()
        prove(z == 42)
        return z

    var z = x()
    prove(z == 42)
