# verus-test: exec_termination.rs::exec_terminating_function_can_call_nonterminating_function
# verus-expect: ok
def a(var i: UInt64):
    while i > 0:
        invariant(0 <= i)
        decreases(i)
        b()
        i -= 1


@partial
def b():
    while True:
        pass
