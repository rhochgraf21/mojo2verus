# verus-test: strings.rs::test_pass_get_char
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
def get_char():
    var x = "hello world"
    prove(x.count_codepoints() == 11)
    var val = String(x[byte=0:1])
    prove("h" == val)
