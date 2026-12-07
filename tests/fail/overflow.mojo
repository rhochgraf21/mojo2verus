# expect-error: possible arithmetic underflow/overflow
# expect-mojo: 5
# Mojo Int wraps silently; strict mode requires proving it never does (P1).
def add(a: Int, b: Int) -> Int:
    return a + b
