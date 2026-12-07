# expect-stage: mojo
# Mojo rejects the failed comptime assert itself.
def rep[n: Int](x: Int) -> Int:
    comptime assert n > 0, "n must be positive"
    return x


def main():
    print(rep[0](1))
