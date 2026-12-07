# expect-error: precondition not satisfied
# expect-mojo: 5
# Mojo returns 0 for x // 0; strict mode rejects any possible zero divisor.
def half(a: Int, b: Int) -> Int:
    return a // b
