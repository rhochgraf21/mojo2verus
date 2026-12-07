# verus-test: loops_havoc.rs::test_nested4_test_havoc_set_merge
# verus-expect: fail 3
# Tuples `(u64, u64)` -> struct P(a, b); nested tuples -> struct Q(l: P, r: P). `let mut x = x;` of a
# parameter -> a `var` (owned, mutable) parameter. `cond()` is @trusted: a Verus exec fn without ensures
# is opaque to callers, while mojo2verus would expose a pure function's result (spec twin) to callers.
@fieldwise_init
struct P(Copyable, Movable):
    var a: UInt64
    var b: UInt64


@fieldwise_init
struct Q(Copyable, Movable):
    var l: P
    var r: P


@trusted
def cond() -> Bool:
    return True


@partial
@requires(a.l.a == 0 and a.l.b == 1 and a.r.a == 10 and a.r.b == 11)
def test(var a: Q):
    while cond():
        if cond():
            a.l.a = 10
        else:
            a.r = P(20, 30)
    prove(a.l.a == 0)  # FAILS


@partial
@requires(a.l.a == 0 and a.l.b == 1 and a.r.a == 10 and a.r.b == 11)
def test2(var a: Q):
    while cond():
        if cond():
            a.l.a = 10
        else:
            a.r = P(20, 30)
    prove(a.l.b == 1)


@partial
@requires(a.l.a == 0 and a.l.b == 1 and a.r.a == 10 and a.r.b == 11)
def test3(var a: Q):
    while cond():
        if cond():
            a.l.a = 10
        else:
            a.r = P(20, 30)
    prove(a.r.a == 10)  # FAILS


@partial
@requires(a.l.a == 0 and a.l.b == 1 and a.r.a == 10 and a.r.b == 11)
def test4(var a: Q):
    while cond():
        if cond():
            a.l.a = 10
        else:
            a.r = P(20, 30)
    prove(a.r.b == 11)  # FAILS
