# verus-test: char.rs::test_char_is_whitespace_fails
# verus-expect: fail 1
# Rust `char` is Mojo `Codepoint`; `'a'` is `Codepoint.ord("a")`. Rust's `is_whitespace` (Unicode
# White_Space) is closest to Mojo's `is_python_space()`; both are False for 'a'.
def test():
    var a = Codepoint.ord("a").is_python_space()
    prove(a)  # FAILS
