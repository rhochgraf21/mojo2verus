# verus-test: let_else.rs::let_else_just_a_normal_var
# verus-expect: fail 1
# The irrefutable `let y = x else { .. };` -> `var y = x` (its else block, which can never run, has no Mojo
# form). `#[verifier::exec_allows_no_decreases_clause]` was only needed for the dead `loop {}`.
def test(x: UInt64):
    var y = x
    prove(y == x)


def test_fails(x: UInt64):
    var y = x
    prove(False)  # FAILS
