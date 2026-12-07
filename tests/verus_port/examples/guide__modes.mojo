# verus-test: examples/guide/modes.rs
# verus-expect: ok
# (expect-warnings in Verus: the file verifies; the warnings are recommends notes.)
# Partial port. Omitted: modules M1/M2 (closed spec functions across modules), spec(checked)
# caller2, and modules MA/MB (private fields, uninterpreted spec function). Natural-number
# subtraction `(i - 1) as nat` is written as Verus clips it: 0 when i == 0.
@spec
def f1(x: int) -> int:
    return x // 2


@proof
def f2(x: int) -> int:
    return x // 2


def f3(x: UInt64) -> UInt64:
    return x // 2


@spec
def min(x: int, y: int) -> int:
    if x <= y:
        return x
    return y


@spec
def min3(x: int, y: int, z: int) -> int:
    return min(x, min(y, z))


@ensures(result == min3(x, y, z))
def compute_min3(x: UInt64, y: UInt64, z: UInt64) -> UInt64:
    var m = x
    if y < m:
        m = y
    if z < m:
        m = z
    return m


def test():
    var m = compute_min3(10, 20, 30)
    prove(m == 10)


def test_consts_infer():
    var u: UInt8 = 1
    prove(0 <= u and u < 2 and 2 < 3 and 3 < 4)


@spec
@recommends(i > 0)
def f(i: nat) -> nat:
    return i - 1 if i > 0 else 0


@proof
def test1():
    prove(f(0) == f(0))


@spec
def caller1() -> nat:
    return f(0)


def main():
    pass
