# verus-test: exec_termination.rs::recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause_fails
# verus-expect: fail 1
@partial
@ensures(result == i)
@decreases(i)
def a(i: UInt64) -> UInt64:
    if i == 0:
        return 0
    else:
        return a(i)  # FAILS
