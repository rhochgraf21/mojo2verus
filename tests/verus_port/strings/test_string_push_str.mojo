# verus-test: strings.rs::test_string_push_str
# verus-expect: ok
# `push('a')` and `push_str("bc")` are `+=`; `s@ == seq!['a', 'b', 'c']` is `s == "abc"`.
def test():
    var s = String()
    s += "a"
    s += "bc"
    prove(s == "abc")
