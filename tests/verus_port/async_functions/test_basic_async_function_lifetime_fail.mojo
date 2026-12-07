# verus-test: async_functions.rs::test_basic_async_function_lifetime_fail
# verus-expect: reject
# `x: &usize` is a `ref` argument. `foo(&x)` borrows `x` for the pending future; assigning `x` before the await must be rejected.
@ensures(result == 1)
async def foo(ref x: UInt) -> UInt:
    return 1


async def bar():
    var x: UInt = 233
    var future = foo(x)
    x = 2333
    var ret = await future^
    x = 2333
