# verus-test: async_functions.rs::test_basic_async_function_ensures_fail
# verus-expect: fail 1
@ensures(result == 2)  # FAILS
async def foo() -> UInt:
    return 1
