# verus-test: adts.rs::test_if_is_variant_underscore_in_name_regression
# verus-expect: ok
# `enum Has_Underscores { More_Underscores, A_Couple_More(nat) }` -> `Variant[More_Underscores, UInt]`
# (unit variant as an empty struct, `nat` -> `UInt`); the `match` in `requires` -> a conditional expression.
from std.utils import Variant


@fieldwise_init
struct More_Underscores(Copyable):
    pass


comptime Has_Underscores = Variant[More_Underscores, UInt]


@proof
@requires(h.isa[UInt]())
@requires(False if h.isa[More_Underscores]() else h[UInt] == 10)
def test(h: Has_Underscores):
    prove(h[UInt] == 10)
