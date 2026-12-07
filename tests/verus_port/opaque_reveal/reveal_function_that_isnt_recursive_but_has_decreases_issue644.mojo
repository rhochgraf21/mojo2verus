# verus-test: opaque_reveal.rs::reveal_function_that_isnt_recursive_but_has_decreases_issue644
# verus-expect: reject
# `assert(e) by { reveal_with_fuel(f, n); }` is `prove(e, by=reveal_with_fuel(f, n))`.
@spec
@decreases(e)
def pow(b: int, e: nat) -> int:
    if e == 0:
        return 1
    else:
        return b * pow(b, e - 1)


@spec
@decreases(e)
def pow2(e: nat) -> nat:
    return pow(2, e)


@proof
def lemma2_5():
    prove(pow2(1) == 0x2, by=reveal_with_fuel(pow2, 3))
