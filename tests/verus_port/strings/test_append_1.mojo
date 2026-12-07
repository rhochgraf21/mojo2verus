# verus-test: strings.rs::test_append_1
# verus-expect: ok
# `("hello ").to_owned()` is `String("hello ")`; `s.append("world")` is `s += "world"`.
@ensures(result == "hello world")
def foo() -> String:
    var s = String("hello ")
    s += "world"
    prove(s == "hello world")
    return s
