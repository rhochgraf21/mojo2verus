# verus-test: strings.rs::test_strlit_neq_soundness
# verus-expect: fail 1
# Rust `const x: &str` is a Mojo `comptime` value.
comptime x = "Hello World"
comptime y = "Gello World"


def test():
    prove(x != y)
    prove(False)  # FAILS
