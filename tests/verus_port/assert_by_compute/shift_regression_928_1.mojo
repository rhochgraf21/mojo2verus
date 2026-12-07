# verus-test: assert_by_compute.rs::shift_regression_928_1
# verus-expect: fail 1
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `pub spec fn id(x: int) -> int;` -> `@spec @trusted` bodyless def; `as u64` -> `UInt64(...)`.
@spec
@trusted
def id(x: int) -> int:
    ...


@proof
def bar():
    prove(UInt64(10) >> UInt64(id(5)) == 0, by=compute)  # FAILS
