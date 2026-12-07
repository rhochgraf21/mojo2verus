# verus-test: exec_closures.rs::closure_local_const
# verus-expect: ok
def foo():
    @ensures(result == 42)
    def x() -> UInt64:
        comptime Z: UInt64 = 42
        return Z

    var z = x()
    prove(z == 42)
