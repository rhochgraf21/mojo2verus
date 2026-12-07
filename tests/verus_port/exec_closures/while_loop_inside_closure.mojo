# verus-test: exec_closures.rs::while_loop_inside_closure
# verus-expect: fail 1
@ensures(result == 0)
def foo() -> UInt64:
    @partial
    @ensures(result == 1)
    def f() -> UInt64:
        while True:
            return UInt64(1)

    prove(False)  # FAILS
    return 0
