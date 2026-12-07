# Found by tests/qa/realworld.py (manual/variables): `struct S(Movable where False)` opts out of Movable, so
# `conforms_to(S, Movable)` is False (it was answered True); transferring it to a `var` argument still works.


struct NonMovable(Movable where False):
    var tag: Int

    def __init__(out self, tag: Int):
        self.tag = tag


def consume(var arg: NonMovable) -> Int:
    return arg.tag


def main():
    print(conforms_to(NonMovable, Movable), conforms_to(NonMovable, AnyType))
    var foo = NonMovable(7)
    print(consume(foo^))
