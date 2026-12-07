# expect-error: possible arithmetic underflow/overflow
# Without @wrapping, overflow must still be ruled out.
@wrapping
def ok(a: Int8) -> Int8:
    return a + 1


def strict(a: Int8) -> Int8:
    return a + 1
