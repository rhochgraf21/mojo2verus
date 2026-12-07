# verus-test: strings.rs::test_concat_2
# verus-expect: ok
# `("hello ").to_owned()` is `String("hello ")`; `s1.concat("world")` is `s1 + "world"`.
@ensures(result != "hello worlds")
def foo() -> String:
    var s1 = String("hello ")
    var s = s1 + "world"
    prove(s != "hello worlds")
    return s
