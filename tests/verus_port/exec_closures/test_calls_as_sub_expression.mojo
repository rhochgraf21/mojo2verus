# verus-test: exec_closures.rs::test_calls_as_sub_expression
# verus-expect: ok
@requires(i == 20)
def some_call(i: UInt64):
    pass


def foo(b: Bool):
    @ensures(result == i)
    def f(i: UInt64) -> UInt64:
        return i

    some_call(f(20))
