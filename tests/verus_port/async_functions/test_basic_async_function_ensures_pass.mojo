# verus-test: async_functions.rs::test_basic_async_function_ensures_pass
# verus-expect: ok
@ensures(result == 1)
async def foo() -> UInt:
    return 1
