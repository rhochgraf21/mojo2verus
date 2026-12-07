# verus-test: modes.rs::let_spec_pass
# verus-expect: ok
# `#[verifier::spec] let x: u64 = 2;` -> `var x = ghost(UInt64(2))`; `assert_` -> `prove`.
def test1():
    var x = ghost(UInt64(2))
    prove(x == 2)
