# verus-test: strings.rs::test_concat_1
# verus-expect: ok
# `("hello ").to_owned()` is `String("hello ")`; `s1.concat("world")` is `s1 + "world"`.
@ensures(result == "hello world")
def foo() -> String:
    var s1 = String("hello ")
    var s = s1 + "world"
    prove(s == "hello world")
    return s
