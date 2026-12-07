// expect-fail: Option::unwrap requires is_some (matches Mojo aborting on an empty .value())
use vstd::prelude::*;
verus! {
fn f(o: Option<i64>) -> i64 { o.unwrap() }
fn main() {}
}
