# verus-test: integer_ring.rs::simple_2
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@ensures((x + y + z) * (x + y + z) == x * x + y * y + z * z + 2 * (x * y + y * z + z * x))
def test(x: int, y: int, z: int):
    pass

