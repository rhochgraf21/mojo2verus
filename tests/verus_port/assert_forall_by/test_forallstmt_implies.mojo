# verus-test: assert_forall_by.rs::test_forallstmt_implies
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body. Verus only warns here (no errors).
@spec
@trusted
def f(x: int) -> Bool:
    ...


@spec
@trusted
def g(x: int) -> Bool:
    ...


@proof
@requires(forall(Int, lambda x: implies(f(x), g(x))))
def x():
    prove(forall(Int, lambda x: implies(f(x), g(x))))
