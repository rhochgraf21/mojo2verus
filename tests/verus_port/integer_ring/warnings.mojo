# verus-test: integer_ring.rs::warnings
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
# Verus verifies with 2 warnings.
@proof
@integer_ring
@requires((d + 1) != 0)
@requires(small_x == x % d)
@requires(small_y == y % d)
@requires(tmp1 == (small_y - small_x) % d)
@requires(tmp2 == (y - x) % d)
@ensures((tmp1 - tmp2) % d == 0)
def foo(x: int, y: int, d: int, small_x: int, small_y: int, tmp1: int, tmp2: int):
    pass

