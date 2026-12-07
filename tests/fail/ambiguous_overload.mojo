# expect-stage: translate
# expect-error: ambiguous call
# Both accept an integer literal; the translator refuses to guess which one Mojo picks.
def h(a: Int) -> Int:
    return 1


def h(a: UInt8) -> Int:
    return 2


def main():
    print(h(5))
