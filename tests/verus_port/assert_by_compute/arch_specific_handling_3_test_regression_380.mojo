# verus-test: assert_by_compute.rs::arch_specific_handling_3_test_regression_380
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `usize` -> `UInt`. Note: mojo2verus fixes `UInt` at 64 bits (Mojo's actual target), while Verus leaves the
# width of `usize` open (32 or 64) unless `global size_of usize` is given.
def test():
    prove((UInt(1) << UInt(20)) != UInt(0), by=compute_only)
    prove((UInt(1) << UInt(100)) == UInt(0), by=compute_only)
