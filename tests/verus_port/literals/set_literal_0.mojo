# verus-test: literals.rs::set_literal_0
# verus-expect: ok
# `set![]` -> `Set[int]()` ghost value; `=~=` -> `==` (extensional in specs).
@proof
def sl():
    var s1 = ghost(Set[int]())
    var s2 = ghost(Set[int]())
    prove(s1 == s2)
