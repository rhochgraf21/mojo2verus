# verus-test: assert_forall_by.rs::test_forallstmt1_fail2
# verus-expect: fail 1
# `assert(e) by { reveal(f1); }` is `prove(e, by=reveal(f1))`; `assert forall|x| P by { reveal(f1); }` is
# `prove(forall(Int, lambda x: P), by=reveal(f1))` (the body only reveals, so it does not need `x`).
@spec
@opaque
def f1(i: int) -> int:
    return i + 1


def forallstmt_test():
    prove(forall(Int, lambda x: f1(x) > x), by=reveal(f1))
    prove(f1(3) == 4)  # FAILS
