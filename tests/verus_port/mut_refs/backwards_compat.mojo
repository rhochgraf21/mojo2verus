# verus-test: mut_refs.rs::backwards_compat
# verus-expect: ok
# `deprecated_postcondition_mut_ref_style(true)` (`*a` in `ensures` = final value) is exactly the meaning of
# `a` in a Mojo `@ensures`; the attribute itself has no counterpart. `*old(a)` -> `old(a)` (`a` in `@requires`).
@requires(a < 255)
@ensures(a == old(a) + 1)
def test(mut a: UInt8):
    a = a + 1


@requires(a < 255)
@ensures(a == old(a) + 1)
def test2(mut a: UInt8):
    test(a)
