# verus-test: examples/rfmig_script.rs
# verus-expect: ok
# The file-level `exec_allows_no_decreases_clause` is @partial on the loops without decreases.
# Partial port: the tracked State1/State2 exercises and the PPtr/PointsTo thread example are
# omitted (tracked permissions). `Ghost((*orig, *dest))` is a ghost snapshot of the two balances.

def main():
    pass


@ensures(result == a or result == b)
@ensures(result >= a and result >= b)
def max(a: UInt64, b: UInt64) -> UInt64:
    if a >= b:
        return a
    return b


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


@fieldwise_init
struct Account(Copyable):
    var balance: UInt64


@requires(orig.balance >= amount)
@requires(dest.balance + amount < 0xFFFFFFFFFFFFFFFF)
@ensures(dest.balance == old(dest).balance + amount)
@ensures(orig.balance == old(orig).balance - amount)
def transfer(mut orig: Account, mut dest: Account, amount: UInt64):
    var pre_orig = ghost(orig.balance)
    var pre_dest = ghost(dest.balance)
    orig.balance = orig.balance - amount
    dest.balance = dest.balance + amount
    prove(orig.balance + dest.balance == pre_orig + pre_dest)


def f(v: List[UInt64]):
    var v1 = ghost(v)
    var v2 = ghost(v)
    prove(len(v1) == len(v2))


@requires(len(v1) == 2 and len(v2) == 3)
@ensures(len(v1) == len(v2))
def g(mut v1: List[UInt64], mut v2: List[UInt64]):
    v1.append(42)
    v1.append(43)
    v2.append(52)


@spec
@recommends(y != 0)
def divide(x: nat, y: nat) -> nat:
    return x // y


@proof
@nonlinear
@requires(y != 0)
@ensures(divide(x, y) <= x)
def div_is_smaller(x: nat, y: nat):
    pass


@ensures(result == x % 8)
def mod8_bw(x: UInt32) -> UInt32:
    prove(x & 7 == x % 8, by=bit_vector)
    return x & 7
