# verus-test: strings.rs::test_strlit_neq
# verus-expect: ok
# Rust `const x: &str` is a Mojo `comptime` value.
comptime x = "Hello World"
comptime y = "Gello World"


def test():
    prove(x != y)
