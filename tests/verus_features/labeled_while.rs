use vstd::prelude::*;
verus! {
// Labeled user loops (so break/continue can leave a run-once `try` loop), and ghost snapshots that keep
// facts about variables the `try` body assigns (Verus havocs loop-modified variables at the loop head).
#[verifier::loop_isolation(false)]
fn f(n: i64) -> (r: i64) requires 0 <= n <= 100, ensures 0 <= r <= n {
    let mut i: i64 = 0;
    'outer: while i < n
        invariant 0 <= i <= n,
        decreases n - i,
    {
        let ghost g_i = i;
        'try1: loop
            invariant i == g_i,
            decreases 0int,
        {
            if i == 5 { break 'outer; }
            if i == 3 { i = i + 1; continue 'outer; }
            break 'try1;
        }
        i = i + 1;
    }
    i
}
fn main() {}
}
