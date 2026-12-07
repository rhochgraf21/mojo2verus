# expect-stage: mojo
# Mojo rejects calling a raising function from a non-raising one outside `try`.
def r() raises -> Int:
    raise "x"


def f() -> Int:
    return r()
