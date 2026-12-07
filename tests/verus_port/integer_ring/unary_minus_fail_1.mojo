# verus-test: integer_ring.rs::unary_minus_fail_1
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
# `i8::MIN as int` is `Int8.MIN`.
@proof
@integer_ring
@ensures(x * Int8.MIN == x * 128)  # FAILS
def bad(x: int):
    pass

