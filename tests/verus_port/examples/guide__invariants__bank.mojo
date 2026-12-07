# verus-test: examples/guide/invariants.rs
# verus-expect: ok
# Partial port of the `bank_spec` / `bank_final` part (the rest is in guide__invariants.mojo).
# `operations: &[i64]` is a `Span[Int64, _]`; `s[..i]` is `s[:i]`; `s.drop_last()` is `s[:len(s) - 1]`,
# `s.last()` is `s[len(s) - 1]`, `s.take(n)` is `s[:n]`; `x as i128` is `Int128(x)`;
# `for i in 0usize..operations.len()` is `for i in range(len(operations))`.
@spec
@decreases(len(s))
def sum(s: List[Int64]) -> int:
    if len(s) == 0:
        return 0
    return sum(s[: len(s) - 1]) + s[len(s) - 1]


@spec
def always_non_negative(s: List[Int64]) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i <= len(s), trigger(sum(s[:i])) >= 0))


@ensures(result == always_non_negative(operations))
def non_negative(operations: Span[Int64, _]) -> Bool:
    var s: Int128 = 0
    for i in range(len(operations)):
        invariant(s == sum(operations[:i]))
        invariant(forall(Int, lambda j: implies(0 <= j and j <= i, trigger(sum(operations[:j])) >= 0)))
        invariant(Int64.MIN <= s and s <= Int64.MAX * i)
        prove(operations[:i] == operations[: i + 1][: i + 1 - 1])
        s = s + Int128(operations[i])
        if s < 0:
            return False
    return True
