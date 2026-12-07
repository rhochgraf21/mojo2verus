use vstd::prelude::*;
verus! {
fn g(x: i64) -> (r: Result<i64, i64>) ensures x < 0 ==> r is Err, x >= 0 ==> (r matches Ok(v) && v == x) { if x < 0 { Err(x) } else { Ok(x) } }
fn f(x: i64) -> (r: Result<i64, i64>)
    ensures r matches Ok(v) ==> v == x + 0, x < 0 ==> r is Err,
{
    let t = match g(x) { Ok(v) => v, Err(e) => return Err(e) };
    Ok(t)
}
fn main() {}
}
