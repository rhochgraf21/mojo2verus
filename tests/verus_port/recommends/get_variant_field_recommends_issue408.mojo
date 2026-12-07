# verus-test: recommends.rs::get_variant_field_recommends_issue408
# verus-expect: fail
# `enum Foo { A(u32), B(bool) }` is `Variant[UInt32, Bool]`; `f->A_0` is `f[UInt32]`.
from std.utils import Variant

comptime Foo = Variant[UInt32, Bool]


@proof
@ensures(f[UInt32] == 10)  # FAILS: nothing establishes f is the A variant
def test_ens(f: Foo):
    pass
