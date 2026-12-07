# `x & (q - 1)` in a bit-vector premise: the arithmetic operand takes the other operand's width.
@requires(q == 8 and 0 <= i and i < 100)
@ensures(result == i % 8)
def low(q: Int, i: Int) -> Int:
    var r = i & (q - 1)
    prove(r == i % 8, by=bit_vector, requires=(r == i & (q - 1), q == 8, 0 <= i, i < 100))
    return r
