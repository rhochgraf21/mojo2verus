use vstd::prelude::*;
verus! {
// The prelude's MojoError: opaque to Verus, built from a string literal.
#[verifier::external_body]
pub struct MojoError {
    msg: std::string::String,
}
impl MojoError {
    #[verifier::external_body]
    pub fn new(s: &str) -> Self { MojoError { msg: s.to_string() } }
}
#[verifier::external_body]
pub fn mojo_print_str(s: &str) { print!("{}", s); }
fn f(x: i64) -> (r: Result<i64, MojoError>) ensures x < 0 ==> r is Err {
    if x < 0 { return Err(MojoError::new("neg")); }
    mojo_print_str("ok");
    Ok(x)
}
fn main() {}
}
