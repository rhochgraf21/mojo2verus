# verus-test: std.rs::rc_arc
# verus-expect: ok
# `Rc` and `Arc` are both Mojo's reference-counted `ArcPointer`; `*x` is `x[]`; `clone` is `.copy()`.
from std.memory import ArcPointer


def foo():
    var x = ArcPointer(5)
    prove(x[] == 5)
    var x1 = x.copy()
    prove(x1[] == 5)
    var y = ArcPointer(5)
    prove(y[] == 5)
    var y1 = y.copy()
    prove(y1[] == 5)
