# verus-test: let_else.rs::test_let_else_ensures_failed_no_unwind_condition2
# verus-expect: fail 1
# Mojo has no `let PAT = e else { .. };`: it becomes `if not x.isa[A](): <else block>` followed by
# `var a = x[A]`. `enum X { A(usize), B(bool) }` -> `Variant[UInt, Bool]`.
# The unused external_body `call_panic() -> !` is omitted.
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
        return True  # FAILS
    var a = x[UInt]
    return True
