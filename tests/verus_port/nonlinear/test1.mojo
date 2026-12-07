# verus-test: nonlinear.rs::test1
# verus-expect: ok
# `#[verifier(nonlinear)]` is `@nonlinear`.
@proof
@nonlinear
@requires(x <= x_bound and y <= y_bound and 0 <= x and 0 <= y)
@ensures(x * y <= x_bound * y_bound)
def lemma_mul_upper_bound(x: int, x_bound: int, y: int, y_bound: int):
    pass
