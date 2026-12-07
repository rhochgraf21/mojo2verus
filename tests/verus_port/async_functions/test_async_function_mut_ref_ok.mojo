# verus-test: async_functions.rs::test_async_function_mut_ref_ok
# verus-expect: ok
@ensures(x == 2333)
async def bar(mut x: UInt):
    x = 2333


async def foo():
    var x: UInt = 233
    var future = bar(x)
    await future^
    prove(x == 2333)
    _ = x  # Mojo may destroy `x` early otherwise (MOCO-771); the translator requires a use after the await
