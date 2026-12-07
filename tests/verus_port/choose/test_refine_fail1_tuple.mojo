# verus-test: choose.rs::test_refine_fail1_tuple
# verus-expect: fail 1
# `choose_tuple::<(nat, nat), _>(|m: nat, n: nat| P).0` is `choose(nat, lambda m, n: P)[0]`.
@spec
def cintf(m: int, n: int) -> Bool:
    return True


@proof
def cnat():
    prove(cintf(-10, -10))
    prove(choose(nat, lambda m, n: cintf(m, n) and m < 0 and n < 0)[0] < 0)  # FAILS
