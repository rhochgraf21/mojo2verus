# verus-test: exec_termination.rs::nontermination_infinite_loop_with_ghost_allowed_with_attribute
# verus-expect: ok
@partial
def a():
    var a = ghost(5)
    while True:
        invariant(a > 0)
        a = ghost(a + 1)
