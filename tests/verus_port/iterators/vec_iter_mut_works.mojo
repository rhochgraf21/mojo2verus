# verus-test: iterators.rs::vec_iter_mut_works
# verus-expect: ok
# `for x in it: v.iter_mut() { *x = 0; }` is `for ref x in v: x = 0`; the prophetic invariant
# `*final(it.seq()[i]) == 0` for visited elements is stated directly about `v`: `v[i] == 0` for
# `i < loop_index()`. `seq![0, 0, 0, 0]` is a list literal.
def client_for_loop():
    var v: List[UInt32] = [1, 2, 3, 4]
    for ref x in v:
        invariant(forall(Int, lambda i: implies(0 <= i and i < loop_index(), v[i] == 0)))
        x = 0
    prove(forall(Int, lambda i: implies(0 <= i and i < len(v), v[i] == 0)))
    prove(v == [0, 0, 0, 0])
