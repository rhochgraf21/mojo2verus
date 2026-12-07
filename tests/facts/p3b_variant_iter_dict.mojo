from std.utils import Variant
from std.collections import Dict, Set

comptime IB = Variant[Int, Bool]

def show(v: IB):
    if v.isa[Int]():
        print("int", v[Int])
    else:
        print("bool", v[Bool])

@fieldwise_init
struct Counter(Iterator, Copyable):
    comptime Element = Int
    var i: Int
    var n: Int
    def __next__(mut self) raises StopIteration -> Int:
        if self.i >= self.n:
            raise StopIteration()
        self.i += 1
        return self.i - 1

@fieldwise_init
struct Range3(Iterable):
    var n: Int
    comptime IteratorType[iterable_mut: Bool, //, iterable_origin: Origin[mut=iterable_mut]]: Iterator = Counter
    def __iter__(ref self) -> Counter:
        return Counter(0, self.n)

@fieldwise_init
struct Box(Copyable):
    var x: Int
    def get[k: Int](self) -> Int:
        return self.x + k
    def mapped[T: Copyable](self, y: T) -> T:
        return y.copy()

def main() raises:
    var v: IB = 3
    show(v)
    v.set[Bool](True)
    show(v)
    var w = IB(False)
    print(v == w)
    v = 7
    show(v)
    var u = v.replace[Bool, Int](False)
    print(u)
    show(v)
    for x in Range3(3):
        print("c", x)
    for x in Range3(2):
        print("r", x)
    var d = Dict[Int, Int]()
    d[5] = 1
    d[1] = 2
    d[9] = 3
    d[1] = 4
    _ = d.pop(5)
    d[5] = 6
    for k in d:
        print("k", k)
    for e in d.items():
        print("kv", e.key, e.value)
    for vv in d.values():
        print("v", vv)
    var s = Set[Int]()
    s.add(4); s.add(2); s.add(8); s.add(2)
    for z in s:
        print("s", z)
    var b = Box(1)
    print(b.get[5](), b.mapped(9))
