# verus-test: examples/summer_school/chapter-2-1.rs
# verus-expect: ok
# The proof block's `assert forall .. by { ... }` becomes its body's assertions followed by the
# forall assertion; `let candidate = 7` is a ghost variable.
@spec
@recommends(1 <= factor)
def divides(factor: nat, candidate: nat) -> Bool:
    return candidate % factor == 0


@spec
def is_prime(candidate: nat) -> Bool:
    return 1 < candidate and forall(nat, lambda factor: implies(1 < factor and factor < candidate, not divides(factor, candidate)))


def main():
    prove(not is_prime(0))
    prove(not is_prime(1))
    prove(is_prime(2))
    prove(is_prime(3))
    prove(divides(2, 6))
    prove(not is_prime(6))
    var candidate = ghost(7)
    prove(not divides(2, candidate))
    prove(not divides(3, candidate))
    prove(not divides(4, candidate))
    prove(not divides(5, candidate))
    prove(not divides(6, candidate))
    prove(forall(nat, lambda factor: implies(1 < factor and factor < candidate, not divides(factor, candidate))))
    prove(is_prime(7))
    prove(divides(3, 9))
    prove(not is_prime(9))
