# Observed on Mojo 1.2.0: Span.reverse() misorders spans of length 1 or 2 mod 4 (from 2 on), for every
# element type tried; List.reverse() is correct. The translator rejects Span.reverse() (no faithful spec).
# Output: the lengths 2 5 6 9 10 13 14 ... for both element types, and none for List.reverse.
def check[T: DType](n: Int) -> Bool:
    var xs = List[Scalar[T]]()
    for i in range(n):
        xs.append(Scalar[T](i))
    var s = Span(xs)
    s.reverse()
    for i in range(n):
        if xs[i] != Scalar[T](n - 1 - i):
            return False
    return True

def main():
    var bad64 = String("")
    var bad8 = String("")
    var badl = String("")
    for n in range(0, 70):
        if not check[DType.int64](n):
            bad64 += String(n) + " "
        if not check[DType.uint8](n):
            bad8 += String(n) + " "
        var xs = List[Int]()
        for i in range(n):
            xs.append(i)
        xs.reverse()
        var ok = True
        for i in range(n):
            if xs[i] != n - 1 - i:
                ok = False
        if not ok:
            badl += String(n) + " "
    print("Span.reverse wrong for Int64 lengths:", bad64)
    print("Span.reverse wrong for UInt8 lengths:", bad8)
    print("List.reverse wrong for lengths:", badl)
