# verus-test: nonlinear.rs::test4
# verus-expect: ok
# `#[verifier(nonlinear)]` is `@nonlinear`.
# Verus int `x / d` with `0 < d` is Euclidean = floor division `x // d`.
@proof
@nonlinear
@requires(0 <= x and 0 < d)
@ensures(0 <= x // d)
def lemma_div_pos_is_pos(x: int, d: int):
    pass
