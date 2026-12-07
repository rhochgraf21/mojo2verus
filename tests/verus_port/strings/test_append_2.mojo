# verus-test: strings.rs::test_append_2
# verus-expect: ok
# `("hello ").to_owned()` is `String("hello ")`; `s.append("world")` is `s += "world"`.
@ensures(result != "hello worlds")
def foo() -> String:
    var s = String("hello ")
    s += "world"
    prove(s != "hello worlds")
    return s
