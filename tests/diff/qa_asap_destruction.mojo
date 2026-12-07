# check-flags: --wrapping
# ASAP destruction (batch 4): Mojo runs a destructor right after the value's last use. This pins the order
# observed in Mojo 1.2 (docs/semantics-facts.md): declarations, field accesses and call arguments, branches
# (the branch that does not use a value destroys it first), raise and return paths, owned arguments, the
# generated destructor (fields in declaration order), field ASAP order in an explicit one, loops.
@fieldwise_init
struct N(Movable):
    var v: Int
    def __deinit__(deinit self):
        print("del", self.v)
    def m(self) -> Int:
        print("m", self.v)
        return self.v

def show(x: Int) -> Int:
    print("show", x)
    return x

def eat(var n: N):
    print("eat start")
    print("eat", n.v)
    print("eat end")

def ignore(var n: N):
    print("ignore body")

def br(c: Bool):
    var a = N(1)
    var b = N(2)
    if c:
        print("then", a.v, b.v)
    else:
        print("else")
    print("after if")

def br2(c: Bool):
    var a = N(3)
    if c:
        print("then", a.v)
    else:
        print("else", a.v)
    print("after if2")

def ex(c: Bool) raises:
    var a = N(4)
    var b = N(5)
    if c:
        raise Error("boom")
    print("use", a.v, b.v)

def ret(c: Bool) -> Int:
    var a = N(6)
    var b = N(7)
    if c:
        return 0
    print("use", a.v, b.v)
    return 1

def retv() -> N:
    var a = N(8)
    var b = N(9)
    print("r", a.v)
    return b^

@fieldwise_init
struct G(Movable):
    var a: N
    var b: N

@fieldwise_init
struct H(Movable):
    var a: N
    var b: N
    def __deinit__(deinit self):
        print("H deinit")
        print("H uses b", self.b.v)
        print("H end")

def main() raises:
    var x = N(10)
    print("after decl")
    var n = N(11)
    var s = n.v + show(5)
    print("s", s)
    eat(N(12))
    ignore(N(13))
    br(True)
    br(False)
    br2(True)
    br2(False)
    try:
        ex(True)
    except e:
        print("caught", e)
    _ = ret(True)
    var r = retv()
    print("got", r.v)
    _ = G(N(14), N(15))
    print("--")
    _ = H(N(16), N(17))
    print("--")
    var y = N(18)
    _ = y.m() + show(1)
    print("after m")
    for i in range(2):
        var z = N(20 + i)
        print("loop", z.v)
        print("loop end")
    print("end")
