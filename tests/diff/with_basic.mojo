struct Guard:
    var depth: Int

    @ensures(self.depth == 0)
    def __init__(out self):
        self.depth = 0

    @requires(self.depth < 100)
    @ensures(result == 42)
    def __enter__(mut self) -> Int:
        print("enter")
        self.depth += 1
        return 42

    def __exit__(mut self):
        print("exit")


@requires(x < 1000)
def early(x: Int) -> Int:
    with Guard() as v:
        if x > 0:
            return v + x
        print("not early")
    return 0


def main():
    with Guard() as v:
        print("body", v)
    print(early(1), early(-1))
