# verus-test: let_else.rs::test_let_else_returns
# verus-expect: ok
# Mojo has no `let PAT = e else { .. };`: it becomes `if not x.isa[A](): <else block>` followed by
# `var a = x[A]`. `enum X { A(usize), B(bool) }` -> `Variant[UInt, Bool]`.
from std.utils import Variant

comptime X = Variant[UInt, Bool]


@spec
def is_a(x: X) -> Bool:
    if x.isa[UInt]():
        return True
    else:
        return False


@ensures(is_a(x) == result)
def f(x: X) -> Bool:
    if not x.isa[UInt]():
        var x2: Bool = False
        return x2
    var a = x[UInt]
    return True
