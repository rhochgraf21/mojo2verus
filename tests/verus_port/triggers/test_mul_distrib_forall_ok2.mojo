# verus-test: triggers.rs::test_mul_distrib_forall_ok2
# verus-expect: ok
@spec
def t(n: nat) -> Bool:
    return True


@proof
@nonlinear
@ensures(forall(nat, lambda a, b, c: implies(t(c), trigger((a + b) * c) == a * c + b * c)))
def mul_distributive_auto():
    pass
