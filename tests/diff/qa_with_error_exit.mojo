# A `with` manager with only `__exit__(self)`: when the body raises, `__exit__()` runs and the error goes on
# to the caller (observed, Mojo 1.2).
struct Scope(ImplicitlyCopyable):
    var label: String
    def __init__(out self, label: String):
        self.label = label
    def __enter__(self) -> Self:
        print("enter", self.label)
        return self
    def __exit__(self):
        print("exit", self.label)

def f(fail: Bool) raises:
    with Scope("a") as s:
        print("body", s.label)
        if fail:
            raise Error("boom")
        print("after")
    print("end")

def main():
    try:
        f(False)
        f(True)
    except e:
        print("caught", e)
