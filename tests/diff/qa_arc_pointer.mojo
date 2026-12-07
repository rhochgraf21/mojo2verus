# check-flags: --wrapping
# std.memory.ArcPointer: every copy refers to the same value, so a write through one copy is seen through the
# others. Writes (`p[] = v`, `p[][k] = v`, `p[].f = v`, `+=`) and mutating method calls on `p[]` take the value,
# update it, and put it back; reads copy it. Proofs know nothing about the shared value (so indexing it needs
# a check on a copy, and arithmetic on it may overflow: this test wraps).

from std.memory import ArcPointer


@fieldwise_init
struct Pair(Copyable):
    var a: Int
    var b: Int


struct Shared(ImplicitlyCopyable):
    var names: ArcPointer[Dict[String, String]]

    def __init__(out self):
        var d: Dict[String, String] = {}
        self.names = ArcPointer(d^)

    def __init__(out self, *, copy: Self):
        self.names = copy.names

    def put(mut self, k: String, v: String):
        self.names[][k] = v

    def get(self, k: String) -> String:
        return self.names[].get(k, default="?")


def main():
    var p = ArcPointer(10)
    var q = p
    q[] = 20
    print(p[])
    p[] += 5
    print(q[])

    var l: List[Int] = [1, 2]
    var xs = ArcPointer(l^)
    var ys = xs
    ys[].append(3)
    print(len(xs[]))
    xs[].append(4)
    var c = ys[].copy()
    if len(c) > 3:
        print(c[0], c[3])

    var pp = ArcPointer(Pair(1, 2))
    var pq = pp
    pq[].b = 9
    print(pp[].a, pp[].b)

    var s1 = Shared()
    var s2 = s1
    s1.put("Flip", "Flop")
    print(s2.get("Flip"), s2.get("x"))
