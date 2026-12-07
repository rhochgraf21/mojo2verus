# verus-test: async_functions.rs::test_basic_async_function_and_await
# verus-expect: ok
@ensures(result == 1)
async def foo() -> UInt:
    return 1


async def bar():
    var future = foo()
    var ret = await future^
    prove(ret == 1)
