# verus-test: loops.rs::loop_invariant_except_break_nonlinear
# verus-expect: ok
@partial
@requires(n >= 1)
@ensures(1 <= result and result <= n)
@ensures(1 <= result * result and result * result <= n)
@ensures(n < (result + 1) * (result + 1))
def integer_square_root(n: UInt32) -> UInt32:
    var result: UInt32 = 1
    while True:
        invariant(1 <= result and result <= n)
        invariant(1 <= result * result and result * result <= n)
        invariant(implies(n != 1, 1 <= result and result < n))
        loop_ensures(1 <= result - 1 and result - 1 <= n)
        loop_ensures(1 <= (result - 1) * (result - 1) and (result - 1) * (result - 1) <= n)
        loop_ensures(n < result * result)
        if result == 1:
            pass
        else:
            prove(1 <= result and result < result * result and result * result <= 4294967295, by=nonlinear,
                  requires=(1 < result and result <= n and n <= 4294967295, 1 <= result * result and result * result <= n))
        result += 1
        if result >= 3:
            prove(1 <= result and result < result * result and result * result <= 18446744073709551615, by=nonlinear,
                  requires=(3 <= result and result <= n,))
        else:
            prove(1 <= result and result <= result * result and result * result <= 18446744073709551615, by=nonlinear,
                  requires=(1 <= result and result < 3,))
        if UInt64(result) * UInt64(result) > UInt64(n):
            break
        prove(implies(n != 1, 1 <= result and result < n), by=nonlinear,
              requires=(1 <= result, result * result <= n, 1 <= n))
    return result - 1
