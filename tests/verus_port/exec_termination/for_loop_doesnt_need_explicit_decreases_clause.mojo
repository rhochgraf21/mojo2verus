# verus-test: exec_termination.rs::for_loop_doesnt_need_explicit_decreases_clause
# verus-expect: ok
def a():
    var i: Int8 = 0
    for x in range(10):
        invariant(i == x * 3)
        i += 3
