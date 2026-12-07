# A manager with both `__exit__(self)` and a generic `__exit__[E](self, err: E) -> Bool`: when the body raises,
# Mojo calls the generic one with the body's error (of its own type); `True` suppresses the error, `False` lets it
# propagate. When the body cannot raise, only `__exit__(self)` runs.

@fieldwise_init
struct Oops(Copyable, Writable):
    var code: Int


struct Guard(ImplicitlyCopyable):
    var name: String
    var suppress: Bool

    def __init__(out self, name: String, suppress: Bool = True):
        self.name = name
        self.suppress = suppress

    def __enter__(self) -> Self:
        print("enter", self.name)
        return self

    def __exit__(self):
        print("exit (no error)", self.name)

    def __exit__[E: AnyType](self, err: E) -> Bool:
        comptime if conforms_to(E, Writable):
            print("exit (error)", self.name, err)
        return self.suppress


def fail() raises Oops:
    raise Oops(1)


def main() raises:
    with Guard("quiet"):
        print("no error here")
    with Guard("g"):
        fail()
    print("suppressed")
    try:
        with Guard("loud", suppress=False):
            fail()
        print("not reached")
    except e:
        print("caught", e.code)
