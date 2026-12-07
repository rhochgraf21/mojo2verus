# verus-test: strings.rs::test_string_push_str_fails
# verus-expect: fail 1
# `push_str` is `+=`.
def test():
    var s = String()
    s += "bc"
    prove(s == "b")  # FAILS
