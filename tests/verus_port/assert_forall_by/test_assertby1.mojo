# verus-test: assert_forall_by.rs::test_assertby1
# verus-expect: ok
# `assert(e) by { reveal(f1); }` is `prove(e, by=reveal(f1))`; `assert forall|x| P by { reveal(f1); }` is
# `prove(forall(Int, lambda x: P), by=reveal(f1))` (the body only reveals, so it does not need `x`).
@spec
@opaque
def f1(i: int) -> int:
    return i + 1


def assertby_test():
    prove(f1(3) > 3, by=reveal(f1))
    prove(f1(3) > 3)
