# verus-test: let_else.rs::let_else_verus_parse_else
# verus-expect: fail 1
# Mojo has no `let PAT = e else { .. };`: it becomes `if not x.isa[A](): <else block>` followed by
# `var a = x[A]`. `enum X { A(usize), B(bool) }` -> `Variant[UInt, Bool]`.
from std.utils import Variant

comptime X = Variant[UInt, Bool]


def stuff(x: X) -> UInt:
    if not x.isa[UInt]():
        prove(False)  # FAILS
        return 0
    var y = x[UInt]
    return y
