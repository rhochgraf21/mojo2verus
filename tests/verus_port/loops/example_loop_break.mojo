# verus-test: loops.rs::example_loop_break
# verus-expect: ok
# invariant_except_break / invariant / ensures -> invariant / invariant / loop_ensures (mojo2verus runs
# loops under loop_isolation(false): plain invariants hold at the loop head, loop_ensures is checked after).
def test():
    var i: Int8 = 0
    while True:
        invariant(i <= 9)
        invariant(0 <= i and i <= 10)
        loop_ensures(1 <= i)
        decreases(10 - i)
        prove(i <= 9)
        i = i + 1
        if i == 10:
            break
    prove(1 <= i and i <= 10)
