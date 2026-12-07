# verus-test: strings.rs::test_string_2_pass
# verus-expect: ok
# `substring_ascii(1, 2)` is `a[byte=1:2]`; `as_str()` is implicit.
def test():
    var a = String("ABC")
    var b = String(a[byte=1:2])
    prove(b == "B")
