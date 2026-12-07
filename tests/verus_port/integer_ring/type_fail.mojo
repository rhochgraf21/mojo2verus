# verus-test: integer_ring.rs::type_fail
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
# FAILS (u32 parameters are not supported by integer_ring)
@proof
@integer_ring
@requires(m != 0)
@requires((x - y) % m == 0)
@ensures((x * z - y * z) % m == 0)
def test(x: UInt32, y: UInt32, z: UInt32, m: int):
    pass

