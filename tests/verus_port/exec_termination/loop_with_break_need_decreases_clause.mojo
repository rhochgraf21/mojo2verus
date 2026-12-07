# verus-test: exec_termination.rs::loop_with_break_need_decreases_clause
# verus-expect: reject
def a():
    var i: Int8 = 0
    while True:  # FAIL
        invariant(i <= 9)
        invariant(0 <= i and i <= 10)
        loop_ensures(1 <= i)
        i = i + 1
        if i == 10:
            break
