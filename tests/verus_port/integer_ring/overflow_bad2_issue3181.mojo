# verus-test: integer_ring.rs::overflow_bad2_issue3181
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@ensures(x * (2147483647 + 1) == x * (0 - 2147483648))  # FAILS
def bad2(x: int):
    pass

