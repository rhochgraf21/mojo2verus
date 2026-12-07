# check-flags: --wrapping
# A Span printed directly (`print(xs[a:])`, manual/python-to-mojo): `[e0, e1]`, String elements unquoted.
def main():
    var r: List[Int] = [12, 80, 45]
    print(r[1:])
    print(r[3:])
    var t: List[String] = ["a", "b"]
    print(t[0:])
    var b: List[Bool] = [True, False]
    print(b[1:], r[:1])
    var u: List[UInt8] = [1, 2]
    print(u[:])
