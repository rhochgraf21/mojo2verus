# verus-test: examples/quantifiers.rs
# verus-expect: ok
# `#![auto]` is the default (no trigger() annotation). Where Verus gives two alternative trigger
# groups (`#![trigger g1(i), g2(j)] #![trigger f1(i, j)]`), only the first group can be written with
# trigger(): marked terms form one multi-trigger.
def main():
    pass


@spec
def f1(i: int, j: int) -> Bool:
    return i <= j


@spec
def f2(i: int, j: int) -> Bool:
    return i >= j


@spec
def g1(i: int) -> int:
    return i + 1


@spec
def g2(i: int) -> int:
    return i + 2


@spec
def g3(i: int) -> int:
    return i + 3


def test_auto():
    prove(forall(int, lambda i, j: implies(i == j, f1(i, j))))
    prove(forall(int, lambda i, j: implies(i == j, f1(i, j) and f1(i, j))))
    prove(forall(int, lambda i, j: implies(i == j, f1(i, j) or f1(j, i))))
    prove(forall(int, lambda i, j: implies(f1(i, j), g1(i) <= g2(j))))
    prove(forall(int, lambda i: g1(i) >= i or g2(g3(i)) >= i))
    prove(forall(int, lambda i, j: implies(i == j, f1(i, j) or f2(j, g1(i)))))
    prove(forall(int, lambda i, j: implies(i == j, f1(i, j) or f1(j, g1(i)))))
    prove(forall(int, lambda i, j: implies(f2(j, i), f1(i, j))))
    prove(forall(int, lambda i, j: g1(i) >= i and g1(j) >= j))
    prove(g1(3) == g2(2))
    prove(exists(int, lambda i, j: g1(i) == g2(j)))


def test_manual():
    prove(forall(int, lambda i, j: implies(f2(j, i), trigger(f1(i, j)))))
    prove(forall(int, lambda i, j: implies(f1(i, j), f1(trigger(g1(i)), trigger(g2(j))))))
    prove(forall(int, lambda i, j: implies(f1(i, j), f1(trigger(g1(i)), trigger(g2(j))))))
    prove(forall(int, lambda i, j: implies(f1(i, j), f1(trigger(g1(i)), trigger(g2(j))))))


@spec
def tr(i: int) -> Bool:
    return True


def test_nat():
    prove(forall(nat, lambda i: i >= 0 and tr(i)))
    prove(tr(300))
    prove(exists(nat, lambda i: i >= 0 and tr(i)))
    prove(exists(UInt16, lambda i: i >= 300 and tr(i)))
