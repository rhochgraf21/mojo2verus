# verus-test: integer_ring.rs::mont_mul_1
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@requires(M != 0)
@requires((a * R - RR * s) % M == 0)
@requires((R_INV * R - 1) % M == 0)
@requires((RR - R * R % M) == 0)
@ensures((a - s * R) % M == 0)
def test(a: int, s: int, R: int, M: int, RR: int, R_INV: int):
    pass

