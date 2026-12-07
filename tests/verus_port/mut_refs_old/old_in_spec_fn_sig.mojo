# verus-test: mut_refs_old.rs::old_in_spec_fn_sig
# verus-expect: reject
@spec
@recommends(old(x) == 0)
def foo(mut x: UInt64) -> UInt64:
    return 0
