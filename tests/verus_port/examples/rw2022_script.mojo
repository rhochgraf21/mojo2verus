# verus-test: examples/rw2022_script.rs
# verus-expect: ok
# The file-level `exec_allows_no_decreases_clause` is @partial on the loops without decreases.

def main():
    pass


@ensures(result == a or result == b)
@ensures(result >= a and result >= b)
def max(a: UInt64, b: UInt64) -> UInt64:
    if a >= b:
        return a
    return b


def max_test2():
    var x: UInt64 = 3
    var y: UInt64 = 4
    var ret = max(x, y)
    prove(ret == 4)


def main_1():
    var x = 3
    var y = 4
    prove(x != y)


@spec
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
        invariant(1 < factor and factor <= candidate)
        invariant(forall(nat, lambda smallerfactor: implies(1 < smallerfactor and smallerfactor < factor, not divides(smallerfactor, candidate))))
        if candidate % factor == 0:
            prove(divides(factor, candidate))
            prove(not is_prime(candidate))
            return False
        factor = factor + 1
    return True


def assertions():
    prove(divides(3, 6))
    prove(divides(12, 24))
    prove(is_prime(2))
    prove(is_prime(3))
    prove(not divides(4, 5))
    prove(is_prime(5))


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


@ensures(result == x % 8)
def mod8_bw(x: UInt32) -> UInt32:
    prove(x & 7 == x % 8, by=bit_vector)
    return x & 7
