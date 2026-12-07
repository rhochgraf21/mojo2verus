# verus-test: async_functions.rs::async_proof_fn
# verus-expect: reject
@proof
async def foo() -> Bool:
    return True
