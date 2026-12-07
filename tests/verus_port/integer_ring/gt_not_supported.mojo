# verus-test: integer_ring.rs::gt_not_supported
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
# requires with > FAILS (not supported)
@proof
@integer_ring
@requires((x - y) % m > 0)
@ensures((x * z + y * z) % m == 0)
def test(x: int, y: int, z: int, m: int):
    pass

