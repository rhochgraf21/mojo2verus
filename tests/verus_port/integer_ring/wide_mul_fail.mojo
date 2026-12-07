# verus-test: integer_ring.rs::wide_mul_fail
# verus-expect: fail 1
# `proof fn f(...) by(integer_ring)` / `#[verifier::integer_ring]` is `@integer_ring` (mirrors `@nonlinear`).
# Mojo `%` is floor modulo where Verus's is Euclidean; they agree on every `% m == 0` and on these identities.
# All integer_ring cases are #[ignore]d in Verus unless built with `--features singular`.
# p7 == x_2 * y_2: originally p7 == x_2 * y_1
@proof
@integer_ring
@requires(x == x_0 + x_1 * B + x_2 * B * B + x_3 * B * B * B)
@requires(y == y_0 + y_1 * B + y_2 * B * B + y_3 * B * B * B)
@requires(p0 == x_0 * y_0)
@requires(p1 == x_1 * y_0)
@requires(p2 == x_0 * y_1)
@requires(p3 == x_2 * y_0)
@requires(p4 == x_1 * y_1)
@requires(p5 == x_0 * y_2)
@requires(p6 == x_3 * y_0)
@requires(p7 == x_2 * y_2)
@requires(p8 == x_1 * y_2)
@requires(p9 == x_0 * y_3)
@requires(p10 == x_3 * y_1)
@requires(p11 == x_2 * y_2)
@requires(p12 == x_1 * y_3)
@requires(p13 == x_3 * y_2)
@requires(p14 == x_2 * y_3)
@requires(p15 == x_3 * y_3)
@ensures(x * y == p0 + (p1 + p2) * B + (p3 + p4 + p5) * B * B + (p6 + p7 + p8 + p9) * B * B * B + (p10 + p11 + p12) * B * B * B * B + (p13 + p14) * B * B * B * B * B + p15 * B * B * B * B * B * B)  # FAILS
def test(B: int, p0: int, p1: int, p2: int, p3: int, p4: int, p5: int, p6: int, p7: int, p8: int, p9: int, p10: int, p11: int, p12: int, p13: int, p14: int, p15: int, x: int, x_0: int, x_1: int, x_2: int, x_3: int, y: int, y_0: int, y_1: int, y_2: int, y_3: int):
    pass

