# verus-test: refs.rs::test_ref_0
# verus-expect: ok
# `let b: &int = &p` is a read-only alias `ref b = p`; the by-value parameter is an owned `var p: Int`
# (a plain register-passed Mojo argument has no memory origin to borrow from); exec `int` -> `Int`.
@requires(p == 12)
def test_ref_0(var p: Int):
    ref b = p
    prove(b == 12)
