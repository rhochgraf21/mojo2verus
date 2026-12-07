# verus-test: loops_no_spinoff.rs::for_loop_vec_iterator
# verus-expect: ok
@partial
@ensures(iff(result, forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] > 0))))
def all_positive(v: List[UInt8]) -> Bool:
    var b: Bool = True
    for x in v:
        invariant(iff(b, forall(Int, lambda i: implies(0 <= i and i < loop_index(), v[i] > 0))))
        b = b and x > 0
    return b
