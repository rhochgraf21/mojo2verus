# Found by tests/qa/fuzz.py: an arithmetic expression assigned to an Optional (`var o: Optional[Int] = x * 2`)
# was rejected: its operands were typed as Optional instead of the element type.
@requires(-100 < x and x < 100)
@ensures(result is not None and result.value() == x * 2 - 1)
def f(x: Int) -> Optional[Int]:
    var o: Optional[Int] = x * 2 - 1
    return o


def main():
    var a: Optional[Int8] = Int8(3) + Int8(4)
    var b: Optional[Int] = -(5 * 7)
    print(f(4).value(), a.value(), b.value())
    # found the same way: builtins gave the Optional type to their arguments
    var c: Optional[Int] = abs(Int(-4))
    var d: Optional[Int] = min(Int(3), Int(-2))
    var g: Optional[Int8] = max(abs(Int8(-7)), Int8(2))
    print(c.value(), d.value(), g.value())
