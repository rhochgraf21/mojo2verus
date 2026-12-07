# verus-test: std.rs::vec_from_elem
# verus-expect: fail 2
# `vec![x; 4]` is `List[X](length=4, fill=x)`; the custom `Clone` is a custom copy constructor with
# the same postcondition (Verus specifies each element as `x` or a clone of it).
struct X(Copyable):
    var u: UInt64

    def __init__(out self, u: UInt64):
        self.u = u

    @ensures(self.u == (copy.u + 1 if copy.u < 1000 else 1000))
    def __init__(out self, *, copy: Self):
        self.u = copy.u + 1 if copy.u < 1000 else 1000


def test1():
    var x = X(0)
    var v = List[X](length=4, fill=x)
    prove(len(v) == 4)
    prove(v[0].u == 0 or v[0].u == 1)
    prove(v[1].u == 0 or v[1].u == 1)
    prove(v[2].u == 0 or v[2].u == 1)
    prove(v[3].u == 0 or v[3].u == 1)


def test2():
    var x = X(0)
    var v = List[X](length=4, fill=x)
    prove(len(v) == 4)
    prove(v[0].u == 0)  # FAILS


def test3():
    var x = X(0)
    var v = List[X](length=4, fill=x)
    prove(len(v) == 4)
    prove(v[0].u == 1)  # FAILS


def test4():
    var v = List[UInt64](length=4, fill=12)
    prove(len(v) == 4)
    prove(v[0] == 12)
    prove(v[1] == 12)
    prove(v[2] == 12)
    prove(v[3] == 12)
