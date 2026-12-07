# verus-test: std.rs::index_vec_out_of_bounds
# verus-expect: fail 1
# `let x = &v[0];` is a `ref` binding to the element.
def stuff[T: Copyable](v: List[T]):
    ref x = v[0]  # FAILS
