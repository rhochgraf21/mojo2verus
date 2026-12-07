# verus-test: std.rs::index_vec_out_of_bounds2
# verus-expect: fail 1
# `v: &Vec<T>` is an immutable (borrowed) List argument; `&v[0]` is a `ref` binding.
def stuff[T: Copyable](v: List[T]):
    ref x = v[0]  # FAILS
