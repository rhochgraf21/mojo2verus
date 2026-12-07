# verus-test: nonlinear.rs::test2
# verus-expect: ok
# `#[verifier(nonlinear)]` is `@nonlinear`.
@proof
@nonlinear
@requires(0 <= x and 0 <= y)
@ensures(0 <= x * y)
def lemma_mul_stay_positive(x: int, y: int):
    pass
