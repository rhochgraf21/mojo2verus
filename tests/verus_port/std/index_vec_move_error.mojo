# verus-test: std.rs::index_vec_move_error
# verus-expect: reject
# Moving a non-copyable element out of a List by indexing: Mojo rejects the implicit copy of a `T`
# that is only `Copyable` (not `ImplicitlyCopyable`), as rustc rejects the move.
def stuff[T: Copyable](v: List[T]):
    var x = v[0]
