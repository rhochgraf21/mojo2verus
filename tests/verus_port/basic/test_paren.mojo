# verus-test: basic.rs::test_paren
# verus-expect: ok
# Rust's nested block/paren expressions have no Mojo syntax; the if/else statements remain.
def test_paren():
    if True:
        pass
    else:
        pass
    if True:
        pass
    else:
        pass
