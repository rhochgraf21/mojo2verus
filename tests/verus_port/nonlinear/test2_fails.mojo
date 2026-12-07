# verus-test: nonlinear.rs::test2_fails
# verus-expect: fail 1
# `#[verifier(nonlinear)]` is `@nonlinear`.
@proof
@nonlinear
@requires(x > y and 3 <= z)
@ensures(y * z > x)  # FAILS
def wrong_lemma_2(x: int, y: int, z: int):
    pass
