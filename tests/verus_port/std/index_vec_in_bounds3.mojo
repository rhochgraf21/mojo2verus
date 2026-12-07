# verus-test: std.rs::index_vec_in_bounds3
# verus-expect: ok
@requires(len(v) > 0)
def stuff(mut v: List[UInt8]):
    ref a = v[0]
    prove(a == v[0])
