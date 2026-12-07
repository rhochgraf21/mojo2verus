# verus-test: operators.rs::type_invariant_preserved_for_div_mod
# verus-expect: ok
# Rust `/` (truncating) -> Mojo `/` on integers (truncating). Rust `%` (truncating remainder) has no
# Mojo operator: Mojo `%` floors; the property checked (the result is in the type's range) is the same.
@requires(b != 0)
def test_u_div(a: UInt64, b: UInt64):
    var x = a / b
    prove(0 <= x <= UInt64.MAX)


@requires(b != 0)
@requires(a != Int64.MIN or b != -1)
def test_i_div(a: Int64, b: Int64):
    var x = a / b
    prove(Int64.MIN <= x <= Int64.MAX)


@requires(b != 0)
def test_u_mod(a: UInt64, b: UInt64):
    var x = a % b
    prove(0 <= x <= UInt64.MAX)


@requires(b != 0)
@requires(a != Int64.MIN or b != -1)
def test_i_mod(a: Int64, b: Int64):
    var x = a % b
    prove(Int64.MIN <= x <= Int64.MAX)
