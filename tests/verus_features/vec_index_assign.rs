use vstd::prelude::*;
verus! {
fn f(v: &mut Vec<i64>) requires v.len() > 2 ensures final(v)@[1] == 9 { v[1] = 9; }
fn main() {}
}
