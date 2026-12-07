# verus-test: strings.rs::test_string_1_fail
# verus-expect: fail 1
# `String::from_str(s)` is `String(s)`.
def test():
    var a = String("A")
    prove(a == "B")  # FAILS
