# verus-test: strings.rs::test_string_2_fail
# verus-expect: fail 1
# `substring_ascii(2, 3)` is `a[byte=2:3]`.
def test():
    var a = String("ABC")
    var b = String(a[byte=2:3])
    prove(b == "C")
    prove(b == "B")  # FAILS
