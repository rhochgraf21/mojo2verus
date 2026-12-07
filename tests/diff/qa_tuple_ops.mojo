# Tuple ordering (lexicographic, Mojo's _compare; Int, String and Bool elements; usable in proofs) and
# `x in t` on a homogeneous tuple.
def main():
    var t = (1, 2)
    var u = (1, 3)
    var w = (1, 2)
    print(t == u, t != u, t < u, t <= u, t > u, t >= u, t < w, t <= w, u > t)
    var a = (2, String("a"), True)
    var b = (2, String("a"), False)
    print(a < b, a > b, a >= b)
    prove(t < u and not (u < t) and t <= w)
    var c = (1, 2, 3)
    var k = 2
    print(k in c, 5 in c, 5 not in c)
