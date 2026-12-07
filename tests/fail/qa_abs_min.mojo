# expect-error: possible arithmetic underflow/overflow
# Outside @wrapping, abs(MIN) (which Mojo wraps to MIN) is an overflow obligation.
def f(x: Int8) -> Int8:
    return abs(x)
