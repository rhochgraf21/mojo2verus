# verus-test: std.rs::index_vec_in_bounds2
# verus-expect: ok
@requires(len(v) > 0)
def stuff(mut v: List[UInt8]):
    var a = v[0]
    v[0] = a
    var v2: List[UInt8] = [0]
    v2[0] = a
    prove(a == v[0])
