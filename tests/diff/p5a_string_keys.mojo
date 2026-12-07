from std.collections import Set
def main() raises:
    var d = Dict[String, Int]()
    d["x"] = 1
    d["y"] = 2
    var k = String("x")
    d[k] = 10
    prove(len(d) == 2)
    print(d["x"], d["y"], k in d, "z" in d, len(d))
    for key in d.keys():
        print(key, end=" ")
    print()
    var s = Set[String]()
    s.add("a")
    s.add(k)
    print(len(s), "a" in s)
    try:
        print(d["nope"])
    except e:
        print("err:", e)
