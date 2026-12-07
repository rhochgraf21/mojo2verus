# verus-test: quantifiers.rs::manual_trigger
# verus-expect: ok
# `#![trigger s[i], s[j]]` (one multi-trigger) is `trigger(s[i])` and `trigger(s[j])` in the same quantifier.
@proof
@requires(5 <= len(s))
@requires(forall(Int, lambda i, j: implies(0 <= i and i < j and j < len(s), trigger(s[i]) != trigger(s[j]))))
def test_distinct3(s: List[int]):
    prove(s[4] != s[2])
