# Dict and Set keyed by a struct of integers (its generated field-by-field `==`): a verified association
# list, so proofs know lookups, membership and sizes; a missing key raises `DictKeyError[Pt]()` as in Mojo.
from std.collections import Set

@fieldwise_init
struct Pt(Copyable, Equatable, Hashable, KeyElement):
    var x: Int
    var y: Int


def main() raises:
    var d = Dict[Pt, Int]()
    d[Pt(1, 2)] = 3
    d[Pt(4, 5)] = 6
    d[Pt(1, 2)] = 7
    var v = d[Pt(1, 2)]
    prove(v == 7)
    print(v, len(d), Pt(4, 5) in d, Pt(9, 9) in d)
    var s = Set[Pt]()
    s.add(Pt(1, 1))
    s.add(Pt(1, 1))
    prove(len(s) == 1)
    print(len(s))
    try:
        print(d[Pt(9, 9)])
    except e:
        print("caught", e)
