// expect-fail: narrowing `as` casts have no specified value without #[verifier::truncate] (so casts go through floormod)
use vstd::prelude::*;
verus! {
fn f(x: i64) {
    let a = x as u8;
    assert(a as int == (x as int) % 256);
}
fn h(x: i64) {
    let a = x as i8;
    assert(a as int == if (x as int) % 256 >= 128 { (x as int) % 256 - 256 } else { (x as int) % 256 });
}
fn g() {
    let x: i64 = 300;
    let a = x as u8;
    assert(a == 44);
    let y: i64 = -1;
    let b = y as u64;
    assert(b == 18446744073709551615u64);
}
fn main() {}
}
