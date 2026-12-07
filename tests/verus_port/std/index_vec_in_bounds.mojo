# verus-test: std.rs::index_vec_in_bounds
# verus-expect: ok
@requires(len(v) > 0)
def stuff(v: List[UInt8]):
    var a = v[0] < v[0]
    prove(a == False)
