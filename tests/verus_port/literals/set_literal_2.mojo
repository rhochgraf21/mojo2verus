# verus-test: literals.rs::set_literal_2
# verus-expect: ok
# `set![2, 4]` -> `{2, 4}` ghost value; `=~=` -> `==`.
@proof
def sl():
    var s1 = ghost({2, 4})
    var s2 = ghost({4, 2})
    prove(s1 == s2)


@proof
def comma_at_end():
    var s1 = ghost({2, 4,})
    var s2 = ghost({4, 2,})
    prove(s1 == s2)
