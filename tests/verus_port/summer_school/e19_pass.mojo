# verus-test: summer_school.rs::e19_pass
# verus-expect: ok
# `usize` indices are `UInt`; exec indexing converts with `Int(i)` (the translator requires Int indices).
# `exec_allows_no_decreases_clause` becomes `@partial`.
@partial
@requires(len(int_vec) > 0)
@ensures(result < len(int_vec))
@ensures(forall(Int, lambda idx: implies(0 <= idx and idx < len(int_vec), int_vec[idx] <= int_vec[result])))
def find_max(int_vec: List[UInt64]) -> UInt:
    var count: UInt = 0
    var max_index: UInt = 0
    while count < UInt(len(int_vec)):
        invariant(max_index < len(int_vec))
        invariant(forall(Int, lambda prioridx: implies(0 <= prioridx and prioridx < count, int_vec[prioridx] <= int_vec[max_index])))
        if int_vec[Int(max_index)] < int_vec[Int(count)]:
            max_index = count
        count = count + 1
    return max_index
