// expect-fail: Verus does not support labeled blocks (so `try` uses a run-once loop)
use vstd::prelude::*;
verus! {
fn f(x: i64) -> (r: i64) ensures x < 0 ==> r == 1, x >= 0 ==> r == 2 {
    let r: Result<(), i64> = 'blk: {
        if x < 0 { break 'blk Err(1); }
        Ok(())
    };
    match r { Ok(()) => 2, Err(e) => e }
}
fn main() {}
}
