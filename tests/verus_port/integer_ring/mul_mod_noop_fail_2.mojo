# verus-test: integer_ring.rs::mul_mod_noop_fail_2
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@requires(m != 0)
@ensures(((x % m) * y) % m == (x * y) % m)
@ensures(((x % m) * (y % m)) % m == (x) % m)  # FAILS
@ensures((x * (y % m)) % m == (x) % m)  # also FAILS (not reported: Verus stops at the first failure)
def test(x: int, y: int, m: int):
    pass

