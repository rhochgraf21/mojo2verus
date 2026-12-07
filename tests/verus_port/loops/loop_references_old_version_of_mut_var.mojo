# verus-test: loops.rs::loop_references_old_version_of_mut_var
# verus-expect: fail 2
# `*old(a)` in loop invariants -> `old(a)`; `*final(a)` in ensures -> `a`.
@partial
@requires(a == 17)
def foo(mut a: UInt64):
    a = 19
    while True:
        invariant(old(a) == 17)
        invariant(a == 19)
        prove(False)  # FAILS


@partial
def foo2(mut a: UInt64):
    while True:
        invariant(old(a) == a)
        pass


@partial
@requires(a == 1234)
def foo3(mut a: UInt64):
    while True:
        invariant(old(a) == 1234)
        pass


@partial
@requires(a == 1234)
def foo4(mut a: UInt64):
    while True:
        invariant(old(a) == 1234)
        a = 8932759


@partial
@requires(a == 1234)
def foo5(mut a: UInt64):
    a = 12
    while True:
        invariant(a == 12)
        prove(a == 12)


@partial
@requires(a < 2000)
@ensures(a == old(a) + 25)
def test_old_in_ensures(mut a: UInt64):
    var i: UInt64 = 0
    while True:
        invariant(old(a) < 2000)
        invariant(0 <= i and i < 25)
        invariant(a == old(a) + i)
        a = a + 1
        i = i + 1
        if i == 25:
            return


@partial
@requires(a < 2000)
@ensures(a == old(a) + 26)
def test_old_in_ensures_fail(mut a: UInt64):
    var i: UInt64 = 0
    while True:
        invariant(old(a) < 2000)
        invariant(0 <= i and i < 25)
        invariant(a == old(a) + i)
        a = a + 1
        i = i + 1
        if i == 25:
            return  # FAILS
