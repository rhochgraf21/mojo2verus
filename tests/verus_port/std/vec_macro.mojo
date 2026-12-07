# verus-test: std.rs::vec_macro
# verus-expect: ok
def test():
    var v: List[Int] = [7, 8, 9]
    prove(len(v) == 3)
    prove(v[0] == 7)
    prove(v[1] == 8)
    prove(v[2] == 9)
