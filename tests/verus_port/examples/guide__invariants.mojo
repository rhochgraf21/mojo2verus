# verus-test: examples/guide/invariants.rs
# verus-expect: ok
# Partial port: fib_checked / fib_checked_no_precondition use vstd's CheckedU64, and
# non_negative uses Seq subranges (`s@[..i]`, take/drop_last); they are omitted.
@spec
@decreases(n)
def fib(n: nat) -> nat:
    if n == 0:
        return 0
    elif n == 1:
        return 1
    return fib(n - 2) + fib(n - 1)


@proof
@requires(i <= j)
@ensures(fib(i) <= fib(j))
@decreases(j - i)
def lemma_fib_is_monotonic(i: nat, j: nat):
    if j < 2:
        pass
    elif i == j:
        pass
    elif i == j - 1:
        pass
    else:
        use_lemma(lemma_fib_is_monotonic(i, j - 1))
        use_lemma(lemma_fib_is_monotonic(i, j - 2))


@requires(fib(n) <= 0xFFFFFFFFFFFFFFFF)
@ensures(result == fib(n))
def fib_impl(n: UInt64) -> UInt64:
    if n == 0:
        return 0
    var prev: UInt64 = 0
    var cur: UInt64 = 1
    var i: UInt64 = 1
    while i < n:
        invariant(0 < i and i <= n)
        invariant(fib(n) <= 0xFFFFFFFFFFFFFFFF)
        invariant(cur == fib(i))
        invariant(prev == fib(i - 1))
        decreases(n - i)
        i = i + 1
        use_lemma(lemma_fib_is_monotonic(i, n))
        var new_cur = cur + prev
        prev = cur
        cur = new_cur
    return cur


def main():
    pass
