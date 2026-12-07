# verus-test: std.rs::index_vec_move_error2
# verus-expect: reject
# As index_vec_move_error, with `v: &mut Vec<T>` -> `mut v: List[T]`.
def stuff[T: Copyable](mut v: List[T]):
    var x = v[0]
