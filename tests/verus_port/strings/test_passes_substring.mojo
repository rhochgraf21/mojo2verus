# verus-test: strings.rs::test_passes_substring
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
# `&'a str` results are owned `String`s; `substring_ascii(0, 5)` is `x[byte=0:5]`.
@ensures(String(result[byte=0:5]) == "Hello")
def test_substring_passes() -> String:
    return "Hello World"


@ensures(String(result[byte=0:5]) == "Hello")
def test_substring_passes2() -> String:
    var x = "Hello World"
    return String(x[byte=0:5])
