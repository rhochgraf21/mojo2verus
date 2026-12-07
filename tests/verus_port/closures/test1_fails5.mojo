# verus-test: closures.rs::test1_fails5
# verus-expect: fail 1
@proof
def refine_takefun(f: def(nat) -> int):
    prove(f(10) >= 0)  # FAILS
