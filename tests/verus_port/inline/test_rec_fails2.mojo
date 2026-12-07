# verus-test: inline.rs::test_rec_fails2
# verus-expect: reject
# `#[verifier(inline)]` dropped; the rejection is for the recursive spec fn without `decreases`.
@spec
def f(n: nat) -> nat:
    if n == 0:
        return 0
    else:
        return f(n - 1)
