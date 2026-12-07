# verus-test: async_functions.rs::async_spec_fn
# verus-expect: reject
@spec
async def foo() -> Bool:
    return True
