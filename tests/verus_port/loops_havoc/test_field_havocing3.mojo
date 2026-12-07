# verus-test: loops_havoc.rs::test_field_havocing3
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
@requires(x.a == 0 and x.b == 1)
def test1(var x: P):
    while cond():
        if cond():
            x.b = 5
        else:
            x = P(1, 1)
    prove(x.a == 0)  # FAILS


@partial
@requires(x.a == 0 and x.b == 1)
def test2(var x: P):
    while cond():
        if cond():
            x = P(1, 1)
        else:
            x.b = 5
    prove(x.a == 0)  # FAILS


@partial
@requires(x.a == 0 and x.b == 1)
def test3(var x: P):
    while cond():
        if cond():
            x.a = 5
        else:
            x.b = 5
    prove(x.a == 0)  # FAILS
