# verus-test: strings.rs::test_fails_substring
# verus-expect: fail 1
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
@ensures(String(result[byte=0:5]) == "Hello")  # FAILS
def test_substring_fails() -> String:
    return "Gello World"
