from std.collections import Dict, Set


@ensures(result >= 0)
def sum_values(d: Dict[Int, Int]) -> Int:
    var total = 0
    for v in d.values():
        invariant(total >= 0 and total <= 1000000)
        if v >= 0 and v <= 100 and total <= 999900:
            total += v
    return total


def main() raises:
    var d = Dict[Int, Int]()
    d[5] = 1
    d[1] = 2
    d[9] = 3
    d[1] = 4
    var p = d.pop(5)
    d[5] = 6
    print(p, len(d))
    for k in d:
        print("k", k)
    for e in d.items():
        print("kv", e.key, e.value)
    print(sum_values(d))
    var s = Set[Int]()
    s.add(4)
    s.add(2)
    s.add(8)
    s.add(2)
    s.remove(4)
    for z in s:
        prove(z in s)
        print("s", z)
    try:
        _ = d.pop(77)
    except err:
        print("err:", err)
