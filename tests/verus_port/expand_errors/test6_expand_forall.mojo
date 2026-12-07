# verus-test: expand_errors.rs::test6_expand_forall
# verus-expect: fail 1
# `--expand-errors` notes are not compared.
@spec
def divides(factor: nat, candidate: nat) -> Bool:
    return candidate % factor == 0


@spec
def is_prime(candidate: nat) -> Bool:
    return 1 < candidate and forall(
        nat, lambda factor: implies(1 < factor and factor < candidate, not divides(factor, candidate))
    )


@proof
def test_trigger():
    prove(is_prime(6))  # FAILS
