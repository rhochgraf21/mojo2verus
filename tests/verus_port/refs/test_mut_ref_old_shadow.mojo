# verus-test: refs.rs::test_mut_ref_old_shadow
# verus-expect: reject
# Shadowing the `mut` argument with `var a = True` (Mojo rejects the redefinition; Rust rejects `old(a)` of a bool).
@ensures(old(a) == a)
def add1(mut a: UInt64):
    var a = True
    prove(old(a) == True)
