use vstd::prelude::*;
verus! {
fn f() {
    let mut a: [i64; 3] = [1, 2, 3];
    a.set(1, 20);
    assert(a@[1] == 20);
    let x = a[2];
    assert(x == 3);
    a[0] = 7;
    assert(a@[0] == 7);
}
fn main() {}
}
