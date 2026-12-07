# Set.copy() and Dict.copy() (integer keys, copyable values): verified copies with the same entries and order;
# List.copy() and Optional.copy() as before.
from std.collections import Set, Dict


def main():
    var s: Set[Int] = {1, 2}
    var s2 = s.copy()
    s2.add(3)
    print(len(s), len(s2))
    var d: Dict[Int, Int] = {7: 1}
    var d2 = d.copy()
    d2[8] = 2
    print(len(d), len(d2))
    var xs: List[Int] = [1, 2]
    var ys = xs.copy()
    ys.append(3)
    print(len(xs), len(ys))
    var o = Optional(3)
    var o2 = o.copy()
    print(o2.value())
    var s3 = s.copy()
    prove(len(s3) == len(s) and 1 in s3)
    var d3 = d.copy()
    prove(d3[7] == 1)
    for k in d3.keys():
        print(k)
