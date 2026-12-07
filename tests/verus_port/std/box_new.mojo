# verus-test: std.rs::box_new
# verus-expect: ok
# `Box<u32>` is Mojo's owning heap pointer `OwnedPointer[UInt32]`; `*x` is `x[]`.
from std.memory import OwnedPointer


def foo():
    var x = OwnedPointer(UInt32(5))
    prove(x[] == 5)
