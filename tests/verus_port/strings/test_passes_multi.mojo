# verus-test: strings.rs::test_passes_multi
# verus-expect: ok
# Verus's `x@` is a `Seq<char>`: `x@.len()` is `count_codepoints()`. Mojo has no char-indexed access;
# `get_char(i)` / `substring_char` / `x@[a..b]` become byte slices `x[byte=a:b]` at the same characters.
# `reveal_strlit` has no counterpart (Mojo literals are always transparent).
def test_multi_passes():
    var a = "a"
    var a_clone = "a"
    var b = "b"
    var c = "c"
    var abc = "abc"
    var cba = "cba"
    var abc_clone = "abc"

    var a0 = String(a[byte=0:1])
    var a0_clone = String(a_clone[byte=0:1])
    var b0 = String(a[byte=0:1])
    var c0 = String(a[byte=0:1])

    prove(a != b)
    prove(b != c)
    prove(a == a)
    prove(a0_clone == a0)

    prove(a == String(abc[byte=0:1]))
    prove(b == String(abc[byte=1:2]))
    prove(c == String(abc[byte=2:3]))

    prove(cba != abc)
    prove(abc == abc_clone)
