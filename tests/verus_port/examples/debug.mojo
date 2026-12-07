# verus-test: examples/debug.rs
# verus-expect: fail 1
# Verus's exec `z: int` parameter has no Mojo counterpart in executable code; it is an `Int` here
# (the failing assertion fails for the same reason: nothing bounds z).
def main():
    pass


@spec
def add_one(i: int) -> int:
    return i + 1


def very_simple(z: Int):
    var x = z
    prove(add_one(x) < 3)
