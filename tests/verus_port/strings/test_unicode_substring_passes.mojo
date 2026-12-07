# verus-test: strings.rs::test_unicode_substring_passes
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
# `substring_char(3, 6)` covers bytes 3..9 (the emoji is 4 bytes).
def test_substring_passes():
    var x = "01234💩"
    prove(x.count_codepoints() == 6)

    var x0 = String(x[byte=0:3])
    prove(x0 == "012")

    var x1 = String(x[byte=3:9])
    prove(x1 == "34💩")
