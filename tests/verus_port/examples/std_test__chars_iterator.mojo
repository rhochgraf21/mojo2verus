# verus-test: examples/std_test/chars_iterator.rs
# verus-expect: ok
# `s.chars()` is Mojo's `s.codepoints()`; `runtime_assert` is `assert`.
def test():
    var s = "abca"
    var chars_it = s.codepoints()
    for c in chars_it:
        var is_expected_char = c == Codepoint.ord("a") or c == Codepoint.ord("b") or c == Codepoint.ord("c")
        assert is_expected_char
    var it2 = s.codepoints()
    var x = it2.next()
    assert x is not None and x.value() == Codepoint.ord("a")
    x = it2.next()
    assert x is not None and x.value() == Codepoint.ord("b")
    x = it2.next()
    assert x is not None and x.value() == Codepoint.ord("c")
    x = it2.next()
    assert x is not None and x.value() == Codepoint.ord("a")
    x = it2.next()
    assert x is None
