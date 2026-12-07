# verus-test: integer_ring.rs::uninterpreted_function
# verus-expect: ok
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
@spec
def square(a: int) -> int:
    return a * a


@spec
def quad(a: int) -> int:
    return a * a * a * a


@proof
@integer_ring
@requires(m != 0)
@requires((square(x) - square(y)) % m == 0)
@requires(square(x) == x * x)
@requires(square(y) == y * y)
@requires(quad(x) == x * x * x * x)
@requires(quad(y) == y * y * y * y)
@ensures((quad(x) - quad(y)) % m == 0)
def test(x: int, y: int, m: int):
    pass

