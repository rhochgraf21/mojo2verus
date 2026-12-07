# verus-test: nonlinear.rs::test3
# verus-expect: ok
# `#[verifier(nonlinear)]` is `@nonlinear`.
@proof
@nonlinear
@requires(x <= y and 0 <= z)
@ensures(x * z <= y * z)
def lemma_inequality_after_mul(x: int, y: int, z: int):
    pass
