# verus-test: loops_no_spinoff.rs::for_loop3
# verus-expect: fail 1
# `iter.seq()[i]` of the range 0..n is i.
@partial
@ensures(len(result) == n)
@ensures(forall(Int, lambda i: implies(0 <= i and i < n, result[i] == i)))
def test_loop(n: UInt32) -> List[UInt32]:
    var v: List[UInt32] = []
    for i in range(n):
        invariant(len(v) == i)
        invariant(forall(Int, lambda k: implies(0 <= k and k < len(v), v[k] == k)))
        v.append(i)
    return v^


@partial
@ensures(len(result) == n)
@ensures(forall(Int, lambda i: implies(0 <= i and i < n, result[i] == i)))
def test_loop_fail(n: UInt32) -> List[UInt32]:
    var v: List[UInt32] = []
    for i in range(n):
        invariant(len(v) == i)
        invariant(forall(Int, lambda k: implies(0 <= k and k < len(v), v[k] == k)))  # FAILS
        v.append(0)
    return v^
