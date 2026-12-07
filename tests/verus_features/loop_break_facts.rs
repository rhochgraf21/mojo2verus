use vstd::prelude::*;
verus! {
// With loop_isolation(false): does a run-once loop keep facts after `break`?
#[verifier::loop_isolation(false)]
fn g(x: i64) -> (r: i64) ensures r == 6, x < 0 ==> r == 6 {
    let mut y: i64 = 5;
    loop decreases 0int {
        y = 6;
        break;
    }
    y
}
// And a while loop with an early break: plain `invariant` + facts at the break point.
#[verifier::loop_isolation(false)]
fn h(n: i64) -> (r: i64) requires n >= 0, ensures r <= n {
    let mut i: i64 = 0;
    while i < n
        invariant 0 <= i <= n,
        decreases n - i,
    {
        if i == 3 { break; }
        i = i + 1;
    }
    i
}
fn main() {}
}
