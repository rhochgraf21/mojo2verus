# verus-test: exec_termination.rs::exec_recursive_function_with_while_loop_with_loop_isolation_false
# verus-expect: ok
@requires(i <= 10)
@decreases(i)
def a(var i: UInt64):
    var initial_i = ghost(i)
    while i > 0 and i <= 10:
        invariant(0 <= i and i <= 10)
        invariant(i <= initial_i)
        decreases(i)
        a(i - 1)
        i -= 1
