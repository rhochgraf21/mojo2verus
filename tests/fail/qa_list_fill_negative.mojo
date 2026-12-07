# expect-stage: verus
# `List[T](length=n, fill=v)`: the translation requires `length >= 0`.


def filled(n: Int) -> List[Int]:
    return List[Int](length=n, fill=0)


def main():
    print(len(filled(3)))
