def main():
    var xs: List[Int] = [10, 20, 30]
    var ys = xs.copy()
    ys.append(40)
    print("len xs after copy+append:", len(xs), len(ys))
    var s = "héllo"
    print("bytes:", s.byte_length(), " cps:", len(s.codepoints()))
    var d = Dict[Int, Int]()
    d[3] = 1
    d[1] = 2
    d[2] = 3
    for k in d:
        print("key", k)
    try:
        print(d[99])
    except e:
        print("dict missing raised:", e)
    var o = Optional[Int]()
    if o:
        print("some")
    else:
        print("none ok")
    var n = 0
    if n:
        print("bad")
    print("truthy list:", Bool(xs))
    var a = -7
    var b = 2
    print("-7/2 vars:", a / b, " -7//2:", a // b)
    var mn = Int.MIN
    var m1 = -1
    print("MIN%-1:", mn % m1)
