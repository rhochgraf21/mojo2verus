# verus-test: structural.rs::test_array_is_structural
# verus-expect: ok
# `T: PartialEq + Structural` -> `T: Equatable`; Rust's `[u32; 3]` -> Mojo `Array[UInt32, 3]`.
@ensures(result == (a == b))
def eq_generic[T: Equatable](a: T, b: T) -> Bool:
    return a == b


def test_array(a: Array[UInt32, 3], b: Array[UInt32, 3]):
    var r = eq_generic(a, b)
    prove(r == (a == b))
