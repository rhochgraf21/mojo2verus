# verus-test: recursion.rs::decreases_inside_choose
# verus-expect: fail 1
# `choose|i: int| P` is `choose(Int, lambda i: P)` (mirrors forall/exists).
@spec
@decreases(n)
def f(n: int) -> Bool:
    if n > 0:
        return 0 == choose(Int, lambda i: f(i))  # FAILS
    else:
        return False
