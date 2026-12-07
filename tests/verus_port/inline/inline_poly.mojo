# verus-test: inline.rs::inline_poly
# verus-expect: fail 1
# `#[verifier::inline]` dropped (encoding hint). `Set<A>` / `Set<int>` -> `Set[A]` / `Set[int]` (spec sets).
@spec
def all_contains[A: Copyable](s1: Set[A]) -> Bool:
    return forall(A, lambda a: a in s1)


@proof
def failing_proof(s: Set[int]):
    prove(all_contains(s))  # FAILS
