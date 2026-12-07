# verus-test: async_functions.rs::unit_return_value_issue2321
# verus-expect: ok
@ensures(x == 0)
async def set_zero(mut x: UInt):
    x = 0
