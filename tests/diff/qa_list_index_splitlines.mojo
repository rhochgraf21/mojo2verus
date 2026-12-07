# check-flags: --wrapping
# List.index/try_index (start/stop, negative bounds, the ValueError message, String elements) as the stdlib
# body, translated and verified; String.splitlines(keepends=) with every line boundary Mojo uses.
def main():
    var xs: List[Int] = [4, 5, 6, 5]
    try:
        print(xs.index(5), xs.index(6))
        print(xs.index(5, start=2), xs.index(5, 0, 2))
        print(xs.index(9))
    except e:
        print("caught", e)
    print(xs.try_index(5).or_else(-1), Bool(xs.try_index(9)), xs.try_index(5, start=-1).or_else(-1), xs.try_index(4, 1, 3).or_else(-1))
    var ss: List[String] = ["a", "b"]
    print(ss.try_index("b").or_else(-1))
    var t = String("a\nb\r\nc\n\nd\re\x1cf")
    var ls = t.splitlines()
    print(len(ls))
    for l in ls:
        print("[", l, "]")
    var k = t.splitlines(keepends=True)
    print(len(k))
    print(len(String("").splitlines()), len(String("x\n").splitlines()))
