# verus-test: default_trait.rs::test_default_string_ok
# verus-expect: ok
# `String::default()` -> `String()`; `a@.len() == 0` -> `a.byte_length() == 0`. `a.is_ascii()` dropped:
# Mojo 1.2's String has no `is_ascii` (partial port).
def test():
    var a = String()
    prove(a.byte_length() == 0)
