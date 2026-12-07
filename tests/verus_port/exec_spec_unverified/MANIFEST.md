# exec_spec_unverified.rs

10 cases: 0 ported, 10 not portable.

Every case tests the `exec_spec_unverified!` macro (vstd::contrib::exec_spec), which compiles spec functions
(including quantifiers over bounded ranges and `char`) into unverified exec code, mixed with
`exec_spec_verified!`, plus the macro's rejection of trait impls. Mojo has no macro system or spec-to-exec
compilation, so none of the cases has a Mojo counterpart.
