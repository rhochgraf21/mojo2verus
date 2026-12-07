# verus-test: exec_closures.rs::test_calls_in_assignments_to_mut_var_fail
# verus-expect: fail 1
def foo(b: Bool):
    @ensures(result == i)
    def f(i: UInt64) -> UInt64:
        return i

    var r = f(5)
    prove(r == 5)
    if b:
        r = f(7)
        prove(r == 7)
    prove(r == 5 or r == 7)
    prove(False)  # FAILS
