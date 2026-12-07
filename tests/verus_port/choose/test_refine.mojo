# verus-test: choose.rs::test_refine
# verus-expect: ok
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def cnatf(n: nat) -> Bool:
    return True


@spec
def cintf(n: int) -> Bool:
    return True


@proof
def cnat():
    prove(choose(nat, lambda n: cnatf(n)) >= 0)
    prove(choose(nat, lambda n: cintf(n) and n < 0) >= 0)
