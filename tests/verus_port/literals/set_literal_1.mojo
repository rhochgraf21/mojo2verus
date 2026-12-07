# verus-test: literals.rs::set_literal_1
# verus-expect: ok
# `set![2int]` -> `{2}` ghost value; `=~=` -> `==`.
@proof
def sl():
    var s1 = ghost({2})
    var s2 = ghost({2})
    prove(s1 == s2)
