# check-flags: --wrapping
# Implicit member references (`brightness(.red)` is `Color.red`), `-> None`, `-> Never` (a normal return is a
# verification error, so the caller knows `fail` does not return), `@inline(.always)`, and `var xs: List = [...]`.
@fieldwise_init
struct Color(ImplicitlyCopyable):
    var v: Int

    comptime red = Color(255)
    comptime black = Color(0)


def brightness(c: Color) -> Int:
    return c.v


def greet(name: String) -> None:
    print("hi", name)


def fail(msg: String) raises -> Never:
    raise Error(msg)


@inline(.always)
def twice(x: Int) -> Int:
    return x * 2


def safe_div(a: Int, b: Int) raises -> Int:
    if b <= 0:
        fail("non-positive divisor")
    return a // b


def main():
    var xs: List = [1, 2, 3]
    print(brightness(.red), brightness(.black), len(xs), twice(4))
    greet("bob")
    try:
        print(safe_div(6, 3))
        print(safe_div(1, 0))
    except e:
        print(e)
