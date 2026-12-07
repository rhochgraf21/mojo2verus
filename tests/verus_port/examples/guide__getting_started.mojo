# verus-test: examples/guide/getting_started.rs
# verus-expect: ok
@spec
def min(x: int, y: int) -> int:
    if x <= y:
        return x
    return y


def main():
    prove(min(10, 20) == 10)
    prove(min(-10, -20) == -20)
    prove(forall(int, lambda i, j: min(i, j) <= i and min(i, j) <= j))
    prove(forall(int, lambda i, j: min(i, j) == i or min(i, j) == j))
    prove(forall(int, lambda i, j: min(i, j) == min(j, i)))
