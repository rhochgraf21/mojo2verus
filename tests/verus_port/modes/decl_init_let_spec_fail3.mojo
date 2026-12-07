# verus-test: modes.rs::decl_init_let_spec_fail3
# verus-expect: fail 1
# `let x: u64;` (late-initialized local of a proof fn) -> `var x: UInt64` (a ghost local).
@proof
def test1():
    var x: UInt64
    x = 2
    x = 3
    prove(False)  # FAILS
