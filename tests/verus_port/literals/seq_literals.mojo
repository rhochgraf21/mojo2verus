# verus-test: literals.rs::seq_literals
# verus-expect: ok
# `seq![...]` -> list literal ghost value (a Seq in specs); `s.index(2)` -> `s[2]`.
@proof
def sl():
    var s1 = ghost([2, 4, 6, 8, 10])
    prove(s1[2] == 6)


@proof
def comma_at_end():
    var s1 = ghost([2, 4, 6, 8, 10,])
    prove(s1[2] == 6)
