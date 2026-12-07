# verus-test: assert_by_compute.rs::mut_ref_and_ghost
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `&mut u64` -> `mut a: UInt64`; `*old(a)` in requires -> `a` (the DSL forbids old() there), `*final(a)` in ensures -> `a`; `let ghost old_a = *a` -> `ghost(a)`.
@requires(a < 1000)
@ensures(a == old(a) + 30)
def test(mut a: UInt64):
    var old_a = ghost(a)
    a = a + 5 * 6
    prove(a == old_a + 5 * 6, by=compute)
