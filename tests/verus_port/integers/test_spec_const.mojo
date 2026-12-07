# verus-test: integers.rs::test_spec_const
# verus-expect: ok
# `spec const X: int = e` -> zero-argument @spec function; vstd add/mul/sub on int -> + * -.
@spec
def f() -> int:
    return 30000000000000000000000 + 20000000000000000000000


@spec
def A() -> int:
    return 30000000000000000000000 + 20000000000000000000000


@spec
def B() -> int:
    return 30000000000000000000000 + 20000000000000000000000


@spec
def M() -> int:
    return 30000000000000000000000 * 20000000000000000000000


@spec
def N() -> int:
    return 30000000000000000000000 * 20000000000000000000000


@spec
def X() -> int:
    return 30000000000000000000000 - 20000000000000000000000


@spec
def Y() -> int:
    return 30000000000000000000000 - 20000000000000000000000


@proof
def test():
    prove(A() == f())
    prove(A() == B())
    prove(M() == N())
    prove(X() == Y())
