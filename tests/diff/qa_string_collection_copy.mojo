# check-flags: --wrapping
# copy() of String-keyed Dicts (Int values) and String Sets: same entries, same order, independent.
from std.collections import Set, Dict


def main():
    var d: Dict[String, Int] = {"b": 2, "a": 1}
    var e = d.copy()
    e["c"] = 3
    d["a"] = 10
    for it in e.items():
        print(it.key, it.value)
    print(len(d), len(e))
    var s: Set[String] = {"q", "p"}
    var t = s.copy()
    t.add("r")
    for v in t:
        print(v)
    print(len(s), len(t))
