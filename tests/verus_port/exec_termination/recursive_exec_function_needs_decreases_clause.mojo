# verus-test: exec_termination.rs::recursive_exec_function_needs_decreases_clause
# verus-expect: reject
@ensures(result == i)
def a(i: UInt64) -> UInt64:
    if i == 0:
        return 0
    else:
        return 1 + a(i - 1)
