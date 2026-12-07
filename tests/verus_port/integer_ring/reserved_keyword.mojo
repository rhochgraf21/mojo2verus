# verus-test: integer_ring.rs::reserved_keyword
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@requires((singular_tmp_1 - y) % m == 0)
@requires(m != 0)
@ensures((singular_tmp_1 * z - y * z) % m == 0)
def test(singular_tmp_1: int, y: int, z: int, m: int):
    pass

