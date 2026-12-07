# exec_spec_verified.rs

52 cases: 0 ported, 52 not portable.

Every case tests the `exec_spec_verified!` macro (vstd::contrib::exec_spec), which compiles spec functions,
structs and enums into verified exec code (`exec_*` functions, `ExecSpecType`, `deep_view` certificates) and
the macro's own rejections (`&self`-only, no trait impls, no generics). Mojo has no macro system and no such
spec-to-exec compilation, so none of the cases has a Mojo counterpart. (The closest mojo2verus feature,
automatic spec twins of pure exec functions, goes the opposite direction.)
