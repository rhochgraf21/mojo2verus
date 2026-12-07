# verus-test: assert_by_compute.rs::fn_calls_bad2
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
@spec
@trusted
def f_no_body(x: nat) -> nat:
    ...


@spec
@trusted
def g_no_body(x: nat) -> nat:
    ...


def test():
    prove(f_no_body(5) == g_no_body(5), by=compute_only)  # FAILS
