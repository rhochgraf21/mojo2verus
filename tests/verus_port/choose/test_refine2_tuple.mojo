# verus-test: choose.rs::test_refine2_tuple
# verus-expect: ok
# `choose_tuple::<(nat, nat), _>(|m: nat, n: nat| P).0` is `choose(nat, lambda m, n: P)[0]`.
@spec
def cnatf(m: nat, n: nat) -> Bool:
    return True


@proof
def cnat():
    prove(cnatf(10, 10))
    prove(choose(nat, lambda m, n: cnatf(m, n) and m >= 10 and n >= 10)[0] >= 10)
