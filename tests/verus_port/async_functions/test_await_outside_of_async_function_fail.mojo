# verus-test: async_functions.rs::test_await_outside_of_async_function_fail
# verus-expect: reject
@ensures(result == 233)
async def foo() -> UInt:
    return 233


def bar():
    var future = foo()
    await future^
