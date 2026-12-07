# verus-test: examples/recursion.rs
# verus-expect: ok
# Partial port: arith_sum_test2/arith_sum_test3 use reveal_with_fuel (no Mojo counterpart) and are
# omitted; the Rust (non-verus) main parsing command-line arguments is omitted.
@spec
@decreases(i)
def arith_sum_int(i: int) -> int:
    if i <= 0:
        return 0
    return i + arith_sum_int(i - 1)


@spec
@opaque
@decreases(i)
def arith_sum_u64(i: UInt64) -> UInt64:
    if i == 0:
        return 0
    return UInt64(i + arith_sum_u64(UInt64(i - 1)))


@proof
@ensures(arith_sum_int(i) >= 0)
@decreases(i)
def arith_sum_int_nonneg(i: nat):
    if i > 0:
        use_lemma(arith_sum_int_nonneg(i - 1))


@proof
def arith_sum_test1():
    prove(arith_sum_int(0) == 0)
    prove(arith_sum_int(1) == 1)
    prove(arith_sum_int(2) == 3)
    prove(arith_sum_int(3) == 6)


@proof
@requires(i <= j)
@ensures(arith_sum_int(i) <= arith_sum_int(j))
@decreases(j)
def arith_sum_monotonic(i: nat, j: nat):
    if i < j:
        use_lemma(arith_sum_monotonic(i, j - 1))


@requires(n < 100)
@ensures(arith_sum_int(n) == result)
def compute_arith_sum(n: UInt64) -> UInt64:
    var sum: UInt64 = 0
    for i in range(n):
        invariant(n < 100)
        invariant(arith_sum_int(i) == sum)
        invariant(sum <= 100 * i)
        sum = sum + (i + 1)
    return sum


def run_arith_sum(n: UInt64) -> UInt64:
    var result: UInt64 = 0
    if n < 100:
        result = compute_arith_sum(n)
    return result


@decreases(100 - n)
def exec_with_decreases(n: UInt64) -> UInt64:
    if n < 100:
        return exec_with_decreases(n + 1)
    return n
