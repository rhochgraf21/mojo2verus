# verus-test: mut_refs_old.rs::old_in_spec_fn
# verus-expect: reject
@spec
def foo(mut x: UInt64) -> UInt64:
    return old(x)
