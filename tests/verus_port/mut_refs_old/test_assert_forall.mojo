# verus-test: mut_refs_old.rs::test_assert_forall
# verus-expect: fail 6
# `assert forall |z| A implies B by { }` -> `prove(forall(Bool, lambda z: implies(A, B)))`.
@spec
def foo(z: Bool) -> Bool:
    return z


@requires(x == 0)
def test1_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(trigger(foo(z)), old(x) == 1)))  # FAILS


@requires(x == 0)
def test2_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(trigger(foo(z)), x == 0)))  # FAILS


@requires(x == 0)
def test3_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(trigger(foo(z)), old(x) == 0 and x == 1)))
    prove(not foo(False))
    prove(foo(True))
    prove(False)  # FAILS


@requires(x == 0)
def test4_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(old(x) != 1, trigger(foo(z)))))  # FAILS


@requires(x == 0)
def test5_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(x != 0, trigger(foo(z)))))  # FAILS


@requires(x == 0)
def test6_assert_forall(mut x: UInt64):
    x = 1
    prove(forall(Bool, lambda z: implies(not (old(x) == 0 and x == 1), trigger(foo(z)))))
    prove(not foo(False))
    prove(foo(True))
    prove(False)  # FAILS
