# verus-test: strings.rs::test_get_unicode_passes
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
def test_get_unicode_passes():
    var x = "Hello"
    var x0 = String(x[byte=0:1])
    prove(x0 == "H")


def test_get_unicode_non_ascii_passes():
    var emoji_with_str = "💩"
    var p = String(emoji_with_str[byte=0:4])
    prove(p == "💩")


def test_get_unicode_non_ascii_passes1():
    var emoji_with_str = "abcdef💩"
    var p = String(emoji_with_str[byte=0:1])
    prove(p == "a")
