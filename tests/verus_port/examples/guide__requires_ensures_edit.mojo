# verus-test: examples/guide/requires_ensures_edit.rs
# verus-expect: ok
# Only the uncommented anchors (post1, post2) are code.
def main():
    var n = octuple(10)
    prove(n == 80)


@requires(-16 <= x1 and x1 < 16)
@ensures(result == 8 * x1)
def octuple(x1: Int8) -> Int8:
    var x2 = x1 + x1
    var x4 = x2 + x2
    return x4 + x4
