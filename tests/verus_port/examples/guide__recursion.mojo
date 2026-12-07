# verus-test: examples/guide/recursion.rs
# verus-expect: ok
# Partial port. Omitted (no Mojo counterpart): the reveal_with_fuel tests (test_triangle_reveal,
# test_triangle_assert_by, test_ackermann, test_even, test_odd), module M (fuel-based even/odd),
# example_decreases_to (decreases_to!), floor_log2 (proof block inside a spec function) and
# floor_log2_via (`decreases .. via`). In tail_triangle the shadowing `let idx = idx + 1` is a new
# name `idx1` (Mojo cannot redeclare an argument); invariant_except_break / loop `ensures` in
# loop_triangle_break are a loop invariant and loop_ensures.
@spec
@decreases(n)
def triangle(n: nat) -> nat:
    if n == 0:
        return 0
    return n + triangle(n - 1)


def test_triangle_step_by_step():
    prove(triangle(0) == 0)
    prove(triangle(1) == 1)
    prove(triangle(2) == 3)
    prove(triangle(3) == 6)
    prove(triangle(4) == 10)
    prove(triangle(5) == 15)
    prove(triangle(6) == 21)
    prove(triangle(7) == 28)
    prove(triangle(8) == 36)
    prove(triangle(9) == 45)
    prove(triangle(10) == 55)


@spec
def min(x: int, y: int) -> int:
    if x <= y:
        return x
    return y


@requires(triangle(n) <= 0xFFFFFFFF)
@ensures(result == triangle(n))
@decreases(n)
def rec_triangle(n: UInt32) -> UInt32:
    if n == 0:
        return 0
    return n + rec_triangle(n - 1)


@requires(triangle(n) <= 0xFFFFFFFF)
@ensures(sum == triangle(n))
@decreases(n)
def mut_triangle(n: UInt32, mut sum: UInt32):
    if n == 0:
        sum = 0
    else:
        mut_triangle(n - 1, sum)
        sum = sum + n


@proof
@ensures(implies(i <= j, triangle(i) <= triangle(j)))
@decreases(j)
def triangle_is_monotonic(i: nat, j: nat):
    if j == 0:
        pass
    else:
        use_lemma(triangle_is_monotonic(i, j - 1))


@requires(idx <= n)
@requires(sum == triangle(idx))
@requires(triangle(n) <= 0xFFFFFFFF)
@ensures(sum == triangle(n))
@decreases(n - idx)
def tail_triangle(n: UInt32, idx: UInt32, mut sum: UInt32):
    if idx < n:
        var idx1 = idx + 1
        prove(sum + idx1 <= 0xFFFFFFFF, by=triangle_is_monotonic(idx1, n))
        sum = sum + idx1
        tail_triangle(n, idx1, sum)


@requires(triangle(n) <= 0xFFFFFFFF)
@ensures(result == triangle(n))
def loop_triangle(n: UInt32) -> UInt32:
    var sum: UInt32 = 0
    var idx: UInt32 = 0
    while idx < n:
        invariant(idx <= n)
        invariant(sum == triangle(idx))
        invariant(triangle(n) <= 0xFFFFFFFF)
        decreases(n - idx)
        idx = idx + 1
        prove(sum + idx <= 0xFFFFFFFF, by=triangle_is_monotonic(idx, n))
        sum = sum + idx
    return sum


@ensures(result == triangle(n) or (result == 0xFFFFFFFF and triangle(n) > 0xFFFFFFFF))
def loop_triangle_return(n: UInt32) -> UInt32:
    var sum: UInt32 = 0
    var idx: UInt32 = 0
    while idx < n:
        invariant(idx <= n)
        invariant(sum == triangle(idx))
        decreases(n - idx)
        idx = idx + 1
        if UInt64(sum) + UInt64(idx) > UInt64(0xFFFFFFFF):
            use_lemma(triangle_is_monotonic(idx, n))
            return 0xFFFFFFFF
        sum = sum + idx
    return sum


@ensures(result == triangle(n) or (result == 0xFFFFFFFF and triangle(n) > 0xFFFFFFFF))
def loop_triangle_break(n: UInt32) -> UInt32:
    var sum: UInt32 = 0
    var idx: UInt32 = 0
    while idx < n:
        invariant(idx <= n)
        invariant(sum == triangle(idx))
        loop_ensures(sum == triangle(n) or (sum == 0xFFFFFFFF and triangle(n) > 0xFFFFFFFF))
        decreases(n - idx)
        idx = idx + 1
        if UInt64(sum) + UInt64(idx) > UInt64(0xFFFFFFFF):
            use_lemma(triangle_is_monotonic(idx, n))
            sum = 0xFFFFFFFF
            break
        sum = sum + idx
    return sum


@requires(triangle(n) <= 0xFFFFFFFF)
@ensures(result == triangle(n))
def for_loop_triangle(n: UInt32) -> UInt32:
    var sum: UInt32 = 0
    for idx in range(n):
        invariant(sum == triangle(idx))
        invariant(triangle(n) <= 0xFFFFFFFF)
        prove(sum + idx + 1 <= 0xFFFFFFFF, by=triangle_is_monotonic(idx + 1, n))
        sum = sum + idx + 1
    return sum


@spec
@decreases(m, n)
def ackermann(m: nat, n: nat) -> nat:
    if m == 0:
        return n + 1
    elif n == 0:
        return ackermann(m - 1, 1)
    return ackermann(m - 1, ackermann(m, n - 1))


@spec
def abs(i: int) -> int:
    if i < 0:
        return -i
    return i


@spec
@decreases(abs(i))
def is_even(i: int) -> Bool:
    if i == 0:
        return True
    elif i > 0:
        return is_odd(i - 1)
    return is_odd(i + 1)


@spec
@decreases(abs(i))
def is_odd(i: int) -> Bool:
    if i == 0:
        return False
    elif i > 0:
        return is_even(i - 1)
    return is_even(i + 1)


@proof
@ensures(iff(is_even(i), i % 2 == 0))
@ensures(iff(is_odd(i), i % 2 == 1))
@decreases(abs(i))
def even_odd_mod2(i: int):
    if i < 0:
        use_lemma(even_odd_mod2(i + 1))
    if i > 0:
        use_lemma(even_odd_mod2(i - 1))


def main():
    pass
