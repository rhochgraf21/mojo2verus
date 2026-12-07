# verus-test: exec_termination.rs::nontermination_infinite_loop_allowed_with_attribute
# verus-expect: ok
@partial
@ensures(False)
def a(i: UInt64) -> UInt64:
    while True:
        pass
