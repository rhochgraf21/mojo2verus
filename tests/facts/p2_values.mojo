def main():
    var o: Optional[Int] = 5
    var n: Optional[Int] = None
    print(o.value(), o.or_else(1), n.or_else(9), Bool(o), Bool(n), o is None, n is None)
    for i in range(10, 0, -3):
        print("down", i)
    for i in range(0, 10, 4):
        print("up", i)
    for i in range(0, 10, 0):
        print("zero", i)
    var x = 300
    print(UInt8(x), Int8(x - 100), Int(UInt.MAX), UInt(-1), Int32(Int64(5000000000)), UInt8(Int8(-1)))
    var t = (1, 2)
    print(t[0], t[1])
    var a, b = t
    print(a, b)
    a, b = b, a
    print(a, b)
    var arr = [1, 2, 3]
    arr[1] = 20
    print(len(arr), arr[1])
    var tt: Tuple[Int, Bool] = (3, True)
    print(tt[0], tt[1])
