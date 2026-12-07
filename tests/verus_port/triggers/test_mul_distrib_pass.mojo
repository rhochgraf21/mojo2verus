# verus-test: triggers.rs::test_mul_distrib_pass
# verus-expect: ok
@proof
@nonlinear
@ensures(forall(nat, lambda a, b, c: trigger((a + b) * c) == a * c + b * c))
def mul_distributive_auto():
    pass


@proof
@requires((a + b) * c == 20 and a * c == 10)
@ensures(b * c == 10)
def test1(a: nat, b: nat, c: nat):
    use_lemma(mul_distributive_auto())
    prove((a + b) * c == a * c + b * c)
