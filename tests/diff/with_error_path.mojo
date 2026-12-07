# An error escaping a `with` block whose manager has only `__exit__(self)`: `__exit__` runs, then the error goes on
# outward (observed, Mojo 1.2; batch 2). (Was a rejection test before this was modeled.)
struct G:
    var n: Int

    def __init__(out self):
        self.n = 0

    def __enter__(mut self) -> Int:
        return 1

    def __exit__(mut self):
        print("exit")


def f() raises:
    with G() as v:
        raise "boom"


def main():
    try:
        f()
    except e:
        print("caught", e)
