# verus-test: integer_ring.rs::mont_mul_2
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@requires(BASE != 0)
@requires(p2_full == ui * m0 + p1_lh)
@requires((p1_full - p1_lh) % BASE == 0)
@requires((m0d * m0 - (BASE - 1)) % BASE == 0)
@requires((ui - p1_full * m0d) % BASE == 0)
@ensures(p2_full % BASE == 0)
def test(p2_full: int, BASE: int, ui: int, m0: int, m0d: int, p1_lh: int, p1_full: int):
    pass

