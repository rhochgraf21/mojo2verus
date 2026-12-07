# verus-test: summer_school.rs::e20_pass_with_ints
# verus-expect: ok
# `usize` indices are `UInt`; exec indexing converts with `Int(i)` (the translator requires Int indices).
# `Seq<u64>.map(|_, u| u as int)` is `map(xs, lambda u: u)` (spec values are mathematical integers).
@spec
def is_sorted(intseq: List[Int]) -> Bool:
    return forall(Int, lambda i, j: implies(0 <= i and i < j and j < len(intseq), intseq[i] <= intseq[j]))


@spec
def view_u64(u64seq: List[UInt64]) -> List[Int]:
    return map(u64seq, lambda u: Int(u))


@partial
@ensures(result == is_sorted(view_u64(intvec)))
def is_seq_sorted(intvec: List[UInt64]) -> Bool:
    if len(intvec) < 2:
        return True
    else:
        var idx: UInt = 0
        while idx < UInt(len(intvec)) - 1:
            invariant(idx < len(intvec))
            invariant(forall(Int, lambda i, j: implies(0 <= i and i < j and j <= idx, intvec[i] <= intvec[j])))
            if intvec[Int(idx)] > intvec[Int(idx + 1)]:
                prove(view_u64(intvec)[idx] > view_u64(intvec)[idx + 1])
                return False
            idx = idx + 1
        return True
