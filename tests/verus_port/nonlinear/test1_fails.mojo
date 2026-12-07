# verus-test: nonlinear.rs::test1_fails
# verus-expect: fail 1
# `#[verifier(nonlinear)]` is `@nonlinear`.
@proof
@nonlinear
@requires(x <= y and 0 <= z)
@ensures(x * z < y * z)  # FAILS
def wrong_lemma_1(x: int, y: int, z: int):
    pass
