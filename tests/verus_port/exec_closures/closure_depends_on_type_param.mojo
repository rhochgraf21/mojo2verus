# verus-test: exec_closures.rs::closure_depends_on_type_param
# verus-expect: ok
def test1[T: Copyable & Deinitable](some_t: T):
    @ensures(result == t)
    def f(t: T) -> T:
        return t.copy()

    var r = f(some_t)
    prove(r == some_t)
