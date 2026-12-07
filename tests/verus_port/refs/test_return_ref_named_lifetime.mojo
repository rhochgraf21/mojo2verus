# verus-test: refs.rs::test_return_ref_named_lifetime
# verus-expect: ok
# The named lifetime `'a` is an explicit origin parameter.
@ensures(result == p)
def return_ref[o: ImmOrigin](ref [o] p: UInt64) -> ref [o] UInt64:
    return p
