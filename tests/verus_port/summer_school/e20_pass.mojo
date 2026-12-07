# verus-test: summer_school.rs::e20_pass
# verus-expect: ok
# `usize` indices are `UInt`; exec indexing converts with `Int(i)` (the translator requires Int indices).
@spec
def is_sorted(seq: List[UInt64]) -> Bool:
    return forall(Int, lambda i, j: implies(0 <= i and i < j and j < len(seq), seq[i] <= seq[j]))


@partial
@ensures(result == is_sorted(vec))
def is_seq_sorted(vec: List[UInt64]) -> Bool:
    if len(vec) < 2:
        return True
    var idx: UInt = 0
    while idx < UInt(len(vec)) - 1:
        invariant(idx < len(vec))
        invariant(forall(Int, lambda i, j: implies(0 <= i and i < j and j <= idx, vec[i] <= vec[j])))
        if vec[Int(idx)] > vec[Int(idx + 1)]:
            return False
        idx = idx + 1
    return True
