# Uncaught errors leave `main` with exit status 1 (stderr is not compared).
def check(x: Int) raises:
    if x > 2:
        raise Error("too big")


def main() raises:
    for i in range(5):
        check(i)
        print("ok", i)
