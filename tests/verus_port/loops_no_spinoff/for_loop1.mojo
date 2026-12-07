# verus-test: loops_no_spinoff.rs::for_loop1
# verus-expect: fail 1
# `assert(x == iter.index())` is omitted: for a 0..10 range the Mojo loop variable is the index itself.
@partial
def test_loop():
    var n: UInt64 = 0
    for x in range(10):
        invariant(n == x * 3)
        prove(x < 10)
        n += 3
    prove(n == 30)


@partial
def test_loop_peek():
    var n: UInt64 = 0
    for x in range(10):
        invariant(n == x * 3)
        prove(x < 10)
        n += 3
    prove(n == 30)


@partial
def test_loop_fail():
    var n: UInt64 = 0
    for x in range(10):
        invariant(n == x * 3)
        prove(x < 9)  # FAILS
        n += 3
    prove(n == 30)
