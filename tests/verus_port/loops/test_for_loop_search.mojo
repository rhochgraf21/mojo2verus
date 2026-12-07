# verus-test: loops.rs::test_for_loop_search
# verus-expect: ok
@ensures(implies(result is None, forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] != target))))
@ensures(implies(result is not None, result.value() < len(v) and v[result.value()] == target))
def find_value(v: List[UInt32], target: UInt32) -> Optional[UInt]:
    var result: Optional[UInt] = None
    var index: UInt = 0
    for x in v:
        invariant(index == loop_index())
        invariant(result is None)
        invariant(index <= len(v))
        invariant(implies(result is None, forall(Int, lambda i: implies(0 <= i and i < loop_index(), v[i] != target))))
        invariant(implies(result is not None, result.value() < len(v) and v[result.value()] == target))
        loop_ensures(implies(result is None, forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] != target))))
        loop_ensures(implies(result is not None, result.value() < len(v) and v[result.value()] == target))
        if x == target:
            result = index
            break
        index += 1
    return result
