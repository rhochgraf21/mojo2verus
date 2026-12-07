# verus-test: strings.rs::test_ascii_handling_passes
# verus-expect: ok
# `get_ascii(i)` is the byte `x.as_bytes()[i]`.
def test_get_ascii_passes():
    var x = "Hello World"
    var x0 = x.as_bytes()[0]
    prove(x0 == 72)
