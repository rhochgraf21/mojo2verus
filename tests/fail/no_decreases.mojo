# expect-error: decreases
# Verus checks termination of loops by default (P23).
def spin(n: Int) -> Int:
    var i = 0
    while i < n:
        i += 1
    return i
