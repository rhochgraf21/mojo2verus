# verus-test: exec_termination.rs::for_loop_with_decreases_clause
# verus-expect: ok
# `iter.index()` of the range 0..10 is the Mojo loop variable x.
def a():
    var i: Int8 = 0
    for x in range(10):
        invariant(i == x * 3)
        decreases(10 - x)
        i += 3
