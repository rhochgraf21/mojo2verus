# verus-test: examples/summer_school/chapter-2-2.rs
# verus-expect: ok
# The file-level `exec_allows_no_decreases_clause` is @partial on test_prime.
@spec
@recommends(1 <= factor)
def divides(factor: nat, candidate: nat) -> Bool:
    return candidate % factor == 0


@spec
def is_prime(candidate: nat) -> Bool:
    return 1 < candidate and forall(nat, lambda factor: implies(1 < factor and factor < candidate, not divides(factor, candidate)))


@partial
@requires(1 < candidate)
@ensures(result == is_prime(candidate))
def test_prime(candidate: UInt64) -> Bool:
    var factor: UInt64 = 2
    while factor < candidate:
        invariant(1 < factor)
        invariant(forall(nat, lambda smallerfactor: implies(1 < smallerfactor and smallerfactor < factor, not divides(smallerfactor, candidate))))
        if candidate % factor == 0:
            prove(divides(factor, candidate))
            return False
        factor = factor + 1
    return True


def main():
    pass
