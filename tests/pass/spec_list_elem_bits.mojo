# A spec over a List[Int64] element keeps its width, so bitwise operators apply.
@spec
def bit(ws: List[Int64], w: Int, m: Int64) -> Bool:
    return (ws[w] & m) != 0


@requires(len(ws) == 1 and ws[0] == 5)
@ensures(bit(ws, 0, 1))
def f(ws: List[Int64]):
    prove((Int64(5) & 1) != 0, by=bit_vector)
