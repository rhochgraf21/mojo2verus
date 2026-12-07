# verus-test: strings.rs::test_unicode_mixed_chars
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
# The Verus case is a proof fn; Mojo strings are executable values, so the port is a `def`.
def test():
    var a = "è ❤️"
    prove(String(a[byte=0:2]) == "è")
