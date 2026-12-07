# verus-test: assert_by_compute.rs::const_in_another_module
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `mod m` / `mod x` dropped (Mojo has no inline modules); `pub const` -> module-level `comptime`.
comptime BIN_HUGE: UInt64 = 12


@proof
def test():
    prove(BIN_HUGE == 12, by=compute_only)
