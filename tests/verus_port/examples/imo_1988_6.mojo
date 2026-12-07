# verus-test: examples/imo_1988_6.rs
# verus-expect: ok
@proof
@nonlinear
@requires(x * x - b * x + c == 0)
@ensures((b - x) * (b - x) - b * (b - x) + c == 0 and (b - x) * x == c)
def vieta_jump(b: int, c: int, x: int):
    pass


@proof
@requires(a * a == 2)
@ensures(False)
def sqrt2_contradiction(a: int):
    prove(implies(a * a == 2, False), by=nonlinear)


@proof
@requires(a >= 0 and b >= 0)
@requires(a * a + b * b == (a * b + 1) * q)
@requires(q > 2 and a < b)
@ensures(result * result == q)
@decreases(a + b, 0)
def is_perfect_square_wlog(a: int, b: int, q: int) -> int:
    if a == 0:
        prove(a * a == 0)
        prove(a * b == 0)
        prove(b * b == q, by=nonlinear, requires=(a == 0, a * a + b * b == (a * b + 1) * q))
        return b
    else:
        prove((a * b + 1) * q == (a * b) * q + q, by=nonlinear)
        prove((a * b) * q == (q * a) * b, by=nonlinear)
        prove(b * b - (q * a) * b + (a * a - q) == 0)
        use_lemma(vieta_jump(q * a, a * a - q, b))
        var b1 = ghost(q * a - b)
        prove(b1 * b1 - (q * a) * b1 + (a * a - q) == 0)
        prove((a * b1 + 1) * q == (a * b1) * q + q, by=nonlinear)
        prove((a * b1) * q == (q * a) * b1, by=nonlinear)
        prove(a * a + b1 * b1 == (a * b1 + 1) * q)
        prove(a > 0)
        prove(b1 * b == a * a - q)
        prove(implies(a >= 0 and b >= 0 and b1 > a and b > a, b1 * b >= a * a), by=nonlinear)
        prove(b1 <= a)
        prove(b1 < b)
        prove(implies(a * a + b1 * b1 == (a * b1 + 1) * q and a >= 1 and q > 2, a * b1 + 1 > 0), by=nonlinear)
        prove(implies(a * b1 + 1 > 0 and a > 0, b1 >= 0), by=nonlinear)
        prove(b1 >= 0)
        return is_perfect_square(a, b1, q)


@proof
@requires(a >= 0 and b >= 0)
@requires(a * a + b * b == (a * b + 1) * q)
@ensures(result * result == q)
@decreases(a + b, 1)
def is_perfect_square(a: int, b: int, q: int) -> int:
    if q < 0:
        prove(implies(a >= 0 and b >= 0 and a * a + b * b == (a * b + 1) * q, q >= 0), by=nonlinear)
        prove(False)
        return 0
    elif q == 0:
        return 0
    elif q == 1:
        return 1
    elif q == 2:
        prove((a - b) * (a - b) == 2, by=nonlinear, requires=(a * a + b * b == (a * b + 1) * 2,))
        use_lemma(sqrt2_contradiction(a - b))
        return 0
    else:
        prove(q > 2)
        if a == b:
            prove(2 * a * a == a * a + a * a, by=nonlinear)
            prove(implies(q > 2, (a * a + 1) * q >= (a * a + 1) * 2), by=nonlinear)
            prove(False)
            return 0
        elif a < b:
            return is_perfect_square_wlog(a, b, q)
        else:
            prove(a > b)
            return is_perfect_square_wlog(b, a, q)


def main():
    pass
