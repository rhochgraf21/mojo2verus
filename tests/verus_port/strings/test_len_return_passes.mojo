# verus-test: strings.rs::test_len_return_passes
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
# `unicode_len()` is `count_codepoints()`.
@ensures(result == 4)
def test_len_return_passes() -> Int:
    return "abcd".count_codepoints()
