# verus-test: triggers.rs::test_mul_distrib_forall_ok
# verus-expect: ok
# `assert forall|a, b, c| P by { }` (empty body) is `prove(forall(..., P))`.
@proof
@nonlinear
@ensures(forall(nat, lambda a, b, c: trigger((a + b) * c) == a * c + b * c))
def mul_distributive_auto():
    prove(forall(nat, lambda a, b, c: trigger((a + b) * c) == a * c + b * c))
