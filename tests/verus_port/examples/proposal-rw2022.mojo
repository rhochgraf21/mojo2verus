# verus-test: examples/proposal-rw2022.rs
# verus-expect: ok
# The file-level `exec_allows_no_decreases_clause` is @partial on the loops without decreases.

@spec
@decreases(n)
def fibo(n: nat) -> nat:
    if n == 0:
        return 0
    elif n == 1:
        return 1
    return fibo(n - 2) + fibo(n - 1)


@proof
@requires(i <= j)
@ensures(fibo(i) <= fibo(j))
@decreases(j - i)
def lemma_fibo_is_monotonic(i: nat, j: nat):
    if j < 2:
        pass
    elif i == j:
        pass
    elif i == j - 1:
        pass
    else:
        use_lemma(lemma_fibo_is_monotonic(i, j - 1))
        use_lemma(lemma_fibo_is_monotonic(i, j - 2))


@spec
def fibo_fits_u64(n: nat) -> Bool:
    return fibo(n) <= 0xFFFFFFFFFFFFFFFF


@partial
@requires(fibo_fits_u64(n))
@ensures(result == fibo(n))
def fibo_impl(n: UInt64) -> UInt64:
    if n == 0:
        return 0
    var prev: UInt64 = 0
    var cur: UInt64 = 1
    var i: UInt64 = 1
    while i < n:
        invariant(0 < i and i <= n)
        invariant(fibo_fits_u64(n))
        invariant(fibo_fits_u64(i))
        invariant(cur == fibo(i))
        invariant(prev == fibo(i - 1))
        i = i + 1
        use_lemma(lemma_fibo_is_monotonic(i, n))
        var new_cur = cur + prev
        prev = cur
        cur = new_cur
    return cur


def main():
    pass
