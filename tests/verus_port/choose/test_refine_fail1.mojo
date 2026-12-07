# verus-test: choose.rs::test_refine_fail1
# verus-expect: fail 1
# `let i = choose|i: int| P` in a proof fn is `var i = ghost(choose(Int, lambda i: P))` (choose mirrors forall/exists).
@spec
def cintf(n: int) -> Bool:
    return True


@proof
def cnat():
    prove(cintf(-10))
    prove(choose(nat, lambda n: cintf(n) and n < 0) < 0)  # FAILS
