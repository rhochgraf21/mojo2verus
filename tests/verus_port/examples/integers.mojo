# verus-test: examples/integers.rs
# verus-expect: ok
# Verus `add(u, u)` is u8 addition truncated to 8 bits: `UInt8(u + u)` in specs.
def main():
    pass


@spec
def add1_int(i: int) -> int:
    return i + 1


@spec
def add1_nat(i: nat) -> nat:
    return i + 1


@spec
@opaque
def add1_nat_opaque(i: nat) -> nat:
    return i + 1


@proof
@ensures(True)
def test0() -> nat:
    return 100


@proof
def test1(i: int, n: nat, u: UInt8):
    prove(n >= 0)
    prove(u >= 0)
    prove(n + n >= 0)
    prove(UInt8(u + u) < 256)
    prove(implies(u < 100, UInt8(u + u) < 250))
    prove(add1_int(u) == u + 1)
    prove(add1_nat(u) == u + 1)
    var n0 = ghost(test0())
    prove(n0 >= 0)
    prove(add1_nat_opaque(5) >= 0)
    prove(n // 2 <= n)
    prove(u // 2 <= u)
    prove(u % 10 < 10)
