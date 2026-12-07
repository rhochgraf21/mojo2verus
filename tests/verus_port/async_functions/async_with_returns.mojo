# verus-test: async_functions.rs::async_with_returns
# verus-expect: fail 2
# `returns 3u64` is `ensures result == 3`.
@ensures(result == 3)
async def foo() -> UInt64:
    return 3


@ensures(result == 3)
async def foo_fails() -> UInt64:
    return 4  # FAILS


async def get_foo():
    var f = await foo()
    prove(f == 3)


async def get_foo_fails():
    var f = await foo()
    prove(f == 4)  # FAILS
