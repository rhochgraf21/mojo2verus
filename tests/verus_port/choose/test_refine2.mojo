# verus-test: choose.rs::test_refine2
# verus-expect: ok
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def cnatf(n: nat) -> Bool:
    return True


@proof
def cnat():
    prove(cnatf(10))
    prove(choose(nat, lambda n: cnatf(n) and n >= 10) >= 10)
