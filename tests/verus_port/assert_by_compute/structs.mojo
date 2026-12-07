# verus-test: assert_by_compute.rs::structs
# verus-expect: ok
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# The block expressions `{ #[verifier::spec] let e1 = Example {..}; P(e1) }` -> a ghost local `e1` before the
# `prove` (Mojo has no block expressions).
@fieldwise_init
struct Example(Copyable):
    var u1: UInt32
    var u2: UInt64
    var b: Bool


def test(e: Example):
    prove(e.u1 == e.u1, by=compute_only)
    prove(e.u2 == e.u2, by=compute_only)
    prove(e.b == e.b, by=compute_only)

    var e1 = ghost(Example(u1=42, u2=0x1_0000_0000, b=False))
    prove(e1.u1 > 5, by=compute_only)
    prove(e1.u2 == 0x1_0000_0000, by=compute_only)
    prove(not e1.b, by=compute_only)
