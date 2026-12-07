# verus-test: structural.rs::test_tuple_is_structural
# verus-expect: ok
# `T: PartialEq + Structural` -> `T: Equatable`; Rust's `(u32, bool)` -> Mojo `Tuple[UInt32, Bool]`.
@ensures(result == (a == b))
def eq_generic[T: Equatable](a: T, b: T) -> Bool:
    return a == b


def test_tuple(a: Tuple[UInt32, Bool], b: Tuple[UInt32, Bool]):
    var r = eq_generic(a, b)
    prove(r == (a == b))
