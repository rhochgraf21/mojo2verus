# verus-test: integer_ring.rs::div_by_zero_fail
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.

@proof
@integer_ring
@ensures(x % x == 0)
def may_div_zero(x: int):
    pass


@proof
def div_by_zero_fails():
    var a = ghost(0)
    use_lemma(may_div_zero(a))
    prove(a % a == 0)  # FAILS, `x` should not be zero
