# std.rs

56 cases: 29 ported, 27 not portable. Ported verdicts matching Verus: 17/29.

Mapping notes: `Vec<T>` -> `List[T]`; `&mut Vec` -> `mut` argument; `&v[i]` -> `ref x = v[i]`; `clone()` ->
`.copy()`; a custom `Clone` impl -> a custom copy constructor `__init__(out self, *, copy: Self)` with the same
`ensures`; `panic!` -> `abort` (std.os); `assert!/assert_eq!/assert_ne!` -> Mojo `assert`; `wrapping_mul` -> `*`
in a `@wrapping` function; `Rc`/`Arc` -> `ArcPointer`, `Box` -> `OwnedPointer`; `a@ == seq![..]` -> deep list `==`.
Partial ports state the failure count of the ported subset in the header.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| rc_arc | ported | `Rc`/`Arc` -> `ArcPointer` | NO: translate failure "only `from std... import` of modeled standard types is supported" (missing feature: ArcPointer) |
| ref_clone | not portable | `clone()` resolving to `&X` reference clone (Rust references) | n/a |
| try_from_self | not portable | `TryInto`/`try_into().unwrap()` (no Mojo counterpart) | n/a |
| external_clone_fail | not portable | `#[verifier(external)]` impl | n/a |
| box_new | ported | `Box<u32>` -> `OwnedPointer[UInt32]` | NO: translate failure (import of `OwnedPointer` not modeled; missing feature) |
| index_vec_out_of_bounds | ported | generic `T` kept | **NO: got ok, Verus fails 1** — the uninstantiated generic function is never emitted (silently not verified) |
| index_vec_out_of_bounds2 | ported | | **NO: got ok** (same) |
| index_vec_out_of_bounds3 | ported | `v[0].copy()` | **NO: got ok** (same) |
| index_vec_in_bounds | ported | | yes |
| index_vec_in_bounds2 | ported | `v.view().index(0)` -> `v[0]` | yes |
| index_vec_in_bounds3 | ported | `&v[0]` -> `ref a = v[0]` | yes |
| index_vec_move_error | ported | Mojo rejects implicit copy of a non-`ImplicitlyCopyable` `T` | yes (rejected at mojo) |
| index_vec_move_error2 | ported | same with `mut v` | yes (rejected at mojo) |
| unsigned_wrapping_mul | ported | | yes |
| unsigned_saturating_mul | not portable | `saturating_mul` (no scalar Mojo counterpart) | n/a |
| signed_wrapping_mul | ported | | yes |
| wrapping_shift | not portable | vstd `wrapping_shl/shr` spec fns with shift amounts >= width | n/a |
| question_mark_option | not portable | `?` operator | n/a |
| question_mark_result | not portable | `Result` / `?` | n/a |
| question_mark_result_uses_from_spec | not portable | `Result`, `From`/`FromSpecImpl` | n/a |
| clone_for_std_types | ported | partial: bool/char/List of them and the custom-Clone `test_vec_fail`; `Vec<&Y>`, deep_view tests (Mojo lists only have a deep view: 2 of the 3 failures) and slice/array deep_view omitted; expect fail 1 | NO: translate failure "custom copy/move initializers are not supported" (missing feature) |
| vec_macro | ported | | yes |
| box_globals_no_trait_conflict | not portable | `Box<u8, A: Allocator>` | n/a |
| phantom_data_is_unit | not portable | `PhantomData` | n/a |
| box_clone | not portable | `Box` of generic `T`, `call_ensures(T::clone, ..)` | n/a |
| derived_unit_clone | not portable | derive attributes / `autoderive_clone_without_spec` | n/a |
| tuple_clone_not_supported | not portable | Verus limitation (tuple `clone` unsupported); Mojo tuple copies are fine | n/a |
| derive_copy | ported | `derive(Clone, Copy)` -> `ImplicitlyCopyable` | yes |
| derive_copy_external_by_default | ported | same code (external-by-default option has no Mojo counterpart) | yes |
| external_derive_attr | not portable | `#[verifier::external_derive]` | n/a |
| external_derive_attr_list | not portable | `#[verifier::external_derive(Clone)]` | n/a |
| vec_index_nounwind | not portable | `no_unwind` | n/a |
| vec_from_elem | ported | `vec![x; 4]` -> `List[X](length=4, fill=x)`, custom copy constructor | NO: translate failure "custom copy/move initializers are not supported" (missing feature) |
| manually_drop | not portable | `ManuallyDrop` | n/a |
| vec_deref_mut | ported | `&mut [u64]` -> `Span(a)` | NO: translate failure "unknown function `Span`" (missing feature) |
| hash_map_entry_api | not portable | HashMap entry API | n/a |
| hash_map_clone_issue1835 | ported | `Dict[UInt64, WeirdPair]`, custom copy constructor | NO: translate failure "custom copy/move initializers are not supported" (missing feature) |
| checked_rem_div_systematic | not portable | `checked_div/rem(_euclid)` (no Mojo counterpart) | n/a |
| checked_next_multiple_of | not portable | `checked_next_multiple_of` | n/a |
| checked_rem_div_systematic_fails | not portable | `checked_*` | n/a |
| nonzero | not portable | `NonZero*` types, `by(compute_only)` | n/a |
| impl_not_issue2519 | ported | enum -> Bool-tag struct, `impl Not` -> `__invert__` | NO: translate failure "unary `~` on B" (missing feature: operator dunders on structs) |
| impl_neg_issue2519 | ported | `impl Neg` -> `__neg__` | NO: translate failure "unary `-` on B" (missing feature) |
| unary_op_of_refs | ported | `by(compute_only)` -> `by=bit_vector` (fixed: previously a plain prove, which fails) | yes |
| binary_op_of_refs | ported | shift amount cast `UInt8(s)` | yes |
| format_ok | not portable | `format!` / format specifiers | n/a |
| format_count_out_of_range | not portable | `format!` width/precision bounds | n/a |
| format_fail | not portable | `Display` impl with `DisplaySpecImpl` | n/a |
| formatting_callers_require_fmt_req | not portable | `Display`/`Debug` spec impls, `to_string` | n/a |
| print_ok | ported | `println!` -> `print` | yes |
| panic_ok | ported | | yes |
| panic_fails | ported | | yes |
| assert_eq_ok | ported | | yes |
| assert_eq_fails | ported | | yes |
| maybe_uninit_write | not portable | `MaybeUninit` | n/a |
| slice_unchecked_specs | ported | `get_unchecked(i)` -> `Span.unsafe_get(i)`, `get_unchecked(a..b)` / `split_at(_mut)_unchecked` -> `unsafe_subspan(offset=, length=)`; `.update` stated pointwise; ghost snapshots inlined | NO: translate failure "unsupported type `Span[UInt8, _]`" (missing feature) |
