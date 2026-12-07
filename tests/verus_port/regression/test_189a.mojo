# verus-test: regression.rs::test_189a
# verus-expect: ok
# `Set::empty().insert(1)` is the ghost set literal `{1}`; `Set::empty()` is `Set[Int32]()`.
@proof
def test_sets_1():
    var s1 = ghost({Int32(1)})
    var s2 = ghost(Set[Int32]())
    prove(not (1 in s2))
    prove(s1 != s2)
