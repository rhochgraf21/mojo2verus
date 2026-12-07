# verus-test: choose.rs::test_refine_tuple
# verus-expect: ok
# `choose_tuple::<(nat, nat), _>(|m: nat, n: nat| P).0` is `choose(nat, lambda m, n: P)[0]`.
@spec
def cnatf(m: nat, n: nat) -> Bool:
    return True


@spec
def cintf(m: int, n: int) -> Bool:
    return True


@proof
def cnat():
    prove(choose(nat, lambda m, n: cnatf(m, n))[0] >= 0)
    prove(choose(nat, lambda m, n: cintf(m, n) and m < 0 and n < 0)[0] >= 0)
