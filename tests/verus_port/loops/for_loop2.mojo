# verus-test: loops.rs::for_loop2
# verus-expect: fail 1
# Under Verus's loop isolation, modifying `end` loses the range bound inside the loop (test_loop_fail);
# mojo2verus runs loops with loop_isolation(false), where the bound is known: legitimate difference
# (loops_no_spinoff.rs::for_loop2 expects Ok for the same code).
# `0..({let z = end; non_spec(); z})` -> the block is evaluated before the loop.
@partial
def test_loop():
    var n: UInt64 = 0
    var end = 10
    for x in range(end):
        invariant(n == x * 3)
        invariant(end == 10)
        prove(x < 10)
        n += 3
    prove(n == 30)


@partial
def test_loop_fail():
    var n: UInt64 = 0
    var end = 10
    for x in range(end):
        invariant(n == x * 3)
        invariant(end == 10)
        prove(x < 10)  # FAILS
        n += 3
        end = end + 0


def non_spec():
    pass


@partial
def test_loop_modes_transient_state():
    var n: UInt64 = 0
    var end = 10
    var z = end
    non_spec()
    for x in range(z):
        invariant(n == x * 3)
        invariant(end == 10)
        n += 3
        end = end + 0
