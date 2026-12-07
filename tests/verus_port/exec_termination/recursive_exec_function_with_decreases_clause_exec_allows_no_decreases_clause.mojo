# verus-test: exec_termination.rs::recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause
# verus-expect: ok
@partial
@ensures(result == i)
@decreases(i)
def a(i: UInt64) -> UInt64:
    if i == 0:
        return 0
    else:
        return 1 + a(i - 1)
