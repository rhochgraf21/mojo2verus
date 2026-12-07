# expect-stage: verus
# Outside @wrapping, `a ** e` must not overflow (Mojo would wrap): an unconstrained cube does not verify.


def cube(a: Int) -> Int:
    return a ** 3


def main():
    print(cube(3))
