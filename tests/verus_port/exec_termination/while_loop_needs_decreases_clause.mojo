# verus-test: exec_termination.rs::while_loop_needs_decreases_clause
# verus-expect: reject
def a():
    var i = 0
    while i < 10:  # FAIL
        invariant(i <= 10)
        i = i + 1
