# verus-test: modes.rs::decl_init_let_spec_fail2
# verus-expect: fail 1
# `let ghost x: u64; proof { x = 2; x = 3; }` -> a late-initialized ghost local:
# `var x: UInt64` then `x = ghost(...)`.
def test1():
    var x: UInt64
    x = ghost(UInt64(2))
    x = ghost(UInt64(3))
    prove(False)  # FAILS
