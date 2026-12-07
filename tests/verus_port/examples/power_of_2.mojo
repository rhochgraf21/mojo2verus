# verus-test: examples/power_of_2.rs
# verus-expect: ok
# Partial port: the shift lemmas (left_shift_by_one, left_shift_by_one_is_mul2, left_shift_is_pow2)
# rely on Verus's `bv << 32 == 0` bit-vector semantics, while a Mojo shift requires its amount to be
# below the bit width; lemma_pow2_unfold3 and lemma_pow2_2e need reveal_with_fuel, and
# lemma_pow2_two_e depends on lemma_pow2_2e. The other pow2 lemmas are kept.
@spec
@decreases(e)
def pow2(e: nat) -> nat:
    if e == 0:
        return 1
    return 2 * pow2(e - 1)


@proof
@ensures(pow2(0) == 1)
def lemma_pow2_0():
    pass


@proof
@requires(e > 0)
@ensures((pow2(e) - 1) // 2 == pow2(e - 1) - 1)
@decreases(e)
def lemma_pow2_make_div(e: nat):
    if e == 1:
        pass
    else:
        use_lemma(lemma_pow2_make_div(e - 1))


@proof
@requires(e > 0)
@ensures(pow2(e) > pow2(e - 1))
@decreases(e)
def lemma_pow2_increase(e: nat):
    if e == 1:
        pass
    else:
        use_lemma(lemma_pow2_increase(e - 1))


@proof
@nonlinear
@requires(x < y)
@ensures(z * x <= z * y)
def lemma_mul_upper_bound(x: nat, y: nat, z: nat):
    pass
