# verus-test: exec_termination.rs::loop_with_break_with_decreases_clause
# verus-expect: ok
# invariant_except_break / invariant / ensures -> invariant / invariant / loop_ensures.
def a():
    var i: Int8 = 0
    while True:
        invariant(i <= 9)
        invariant(0 <= i and i <= 10)
        loop_ensures(1 <= i)
        decreases(10 - i)
        i = i + 1
        if i == 10:
            break
