# verus-test: strings.rs::test_fails_len
# verus-expect: fail 1
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
def len_fails():
    var x = "abcdef"
    prove(x.count_codepoints() == 1)  # FAILS
