# expect-error: precondition not satisfied
# Mojo aborts on out-of-bounds (and negative) indices (P4/P5).
def first(xs: List[Int]) -> Int:
    return xs[0]
