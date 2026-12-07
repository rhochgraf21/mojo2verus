# verus-test: exec_termination.rs::nested_while_loops_need_decreases_clauses
# verus-expect: reject
def a():
    var i = 0
    var j = 0
    while i < 10:
        invariant(i <= 10)
        invariant(j <= 5)
        decreases(10 - i)
        i = i + 1
        while j < 5:  # FAIL
            invariant(j <= 5)
            j = j + 1
