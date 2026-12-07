# verus-test: assert_by_compute.rs::ctor_field_order
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `int` fields -> `Int`; `S { b: 2, a: 1 }` -> keyword arguments `S(b=2, a=1)`.
@fieldwise_init
struct S(Copyable, Equatable):
    var a: Int
    var b: Int


@proof
@ensures(False)
def bad():
    prove(S(a=1, b=2) != S(b=2, a=1), by=compute_only)
