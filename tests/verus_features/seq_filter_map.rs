use vstd::prelude::*;
verus! {
fn evens_sq(xs: &Vec<i64>, t: i64) -> (r: Vec<i64>)
    requires forall|i: int| 0 <= i < xs@.len() ==> -1000 <= #[trigger] xs@[i] <= 1000,
    ensures r@ == xs@.filter(|x: i64| x % 2 == 0 && x > t).map_values(|x: i64| (x + 1) as i64),
{
    let mut r: Vec<i64> = Vec::new();
    let n = xs.len();
    let mut k: usize = 0;
    while k < n
        invariant
            k <= n, n == xs.len(),
            forall|i: int| 0 <= i < xs@.len() ==> -1000 <= #[trigger] xs@[i] <= 1000,
            r@ == xs@.subrange(0, k as int).filter(|x: i64| x % 2 == 0 && x > t).map_values(|x: i64| (x + 1) as i64),
        decreases n - k,
    {
        let x = xs[k];
        proof {
            let s = xs@.subrange(0, k as int + 1);
            assert(s.drop_last() =~= xs@.subrange(0, k as int));
            reveal_with_fuel(Seq::filter, 1);
        }
        if x % 2 == 0 && x > t {
            r.push(x + 1);
            proof {
                let pre = xs@.subrange(0, k as int).filter(|x: i64| x % 2 == 0 && x > t);
                assert(r@ =~= pre.push(x).map_values(|x: i64| (x + 1) as i64));
            }
        }
        k = k + 1;
    }
    proof { assert(xs@.subrange(0, n as int) =~= xs@); }
    r
}
fn main() {}
}
