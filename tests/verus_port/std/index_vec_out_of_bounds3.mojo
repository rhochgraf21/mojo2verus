# verus-test: std.rs::index_vec_out_of_bounds3
# verus-expect: fail 1
# `let x = v[0];` copies the element out (Rust needs `T: Copy` to compile it).
def stuff[T: Copyable & Deinitable](v: List[T]):
    var x = v[0].copy()  # FAILS
