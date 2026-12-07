# atomic_lib.rs

36 cases: 24 ported (22/24 verdicts match Verus), 12 not portable.

Ports use `from m2v import PAtomic*, Permission*` (vstd `atomic::PAtomic*` / `Permission*`). Each test body sits
in `def test()` as in Verus's `test_body`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_atomic_u64_pass | ported | `PAtomic*::new(5)` -> `Permission*()` + `PAtomic*(perm, 5)`; `perm.view().value` -> `perm.value()`; `Tracked(&perm)`/`Tracked(&mut perm)` -> `perm`; `equal(l, Result::Err(4))` -> `not r` (compare_exchange returns is_ok as a Bool; the Err payload equals the unchanged `perm.value()`); `!` -> `~`; shadowed `let l` -> reassignment | yes (expect ok, got ok) |
| test_atomic_u64_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_u32_pass | ported | as test_atomic_u64_pass | yes (expect ok, got ok) |
| test_atomic_u32_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_u16_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_u16_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_u8_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_u8_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_i64_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_i64_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_i32_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_i32_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_i16_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_i16_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_i8_pass | ported | as test_atomic_u64_pass; the `assume`d bitwise facts kept as `assume` | yes (expect ok, got ok) |
| test_atomic_i8_smoke | ported | pass body + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_atomic_bool_pass | ported | as test_atomic_u64_pass | NO (expect ok, got mojo failure): GAP - `m2v.PAtomicBool` has no fetch_or/fetch_and/fetch_xor/fetch_nand (`mojo build`: "'PAtomicBool' value has no attribute 'fetch_or'"; the translator also rejects them: "Bool atomics have load/store/swap/compare_exchange") |
| test_atomic_bool_smoke | ported | pass body + final `prove(False)  # FAILS` | NO (expect fail 1, got mojo failure): same gap as test_atomic_bool_pass |
| test_unsigned_add_overflow_fail | ported | PAtomicU32 fetch_add overflow; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_unsigned_sub_underflow_fail | ported | PAtomicU32 fetch_sub underflow; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_signed_add_overflow_fail | ported | PAtomicI32; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_signed_add_underflow_fail | ported | PAtomicI32; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_signed_sub_overflow_fail | ported | PAtomicI32; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_signed_sub_underflow_fail | ported | PAtomicI32; the result is discarded (`_ =`) | yes (expect fail 1, got fail 1) |
| test_atomic_usize_32_pass | not portable | `global size_of usize == 4`: Mojo `UInt`/`Int` are 64-bit, and m2v has no PAtomicUsize/PAtomicIsize | n/a |
| test_atomic_usize_32_fail | not portable | `global size_of usize == 4`: Mojo `UInt`/`Int` are 64-bit, and m2v has no PAtomicUsize/PAtomicIsize | n/a |
| test_atomic_isize_32_pass | not portable | `global size_of usize == 4`: Mojo `UInt`/`Int` are 64-bit, and m2v has no PAtomicUsize/PAtomicIsize | n/a |
| test_atomic_isize_32_fail | not portable | `global size_of usize == 4`: Mojo `UInt`/`Int` are 64-bit, and m2v has no PAtomicUsize/PAtomicIsize | n/a |
| test_atomic_usize_64_pass | not portable | GAP: m2v has no PAtomicUsize/PAtomicIsize (`UInt`/`Int` atomics); the body is test_atomic_u64/i64 (ported) | n/a |
| test_atomic_usize_64_fail | not portable | GAP: m2v has no PAtomicUsize/PAtomicIsize (`UInt`/`Int` atomics); the body is test_atomic_u64/i64 (ported) | n/a |
| test_atomic_isize_64_pass | not portable | GAP: m2v has no PAtomicUsize/PAtomicIsize (`UInt`/`Int` atomics); the body is test_atomic_u64/i64 (ported) | n/a |
| test_atomic_isize_64_fail | not portable | GAP: m2v has no PAtomicUsize/PAtomicIsize (`UInt`/`Int` atomics); the body is test_atomic_u64/i64 (ported) | n/a |
| test_from_ptr_round_trip | not portable | `PAtomicU64::from_ptr_load/store/swap` on a raw pointer with a `raw_ptr::PointsTo<u64>` (not in m2v) | n/a |
| test_from_ptr_store_then_swap | not portable | `PAtomicU64::from_ptr_load/store/swap` on a raw pointer with a `raw_ptr::PointsTo<u64>` (not in m2v) | n/a |
| test_from_ptr_swap_uninit | not portable | `PAtomicU64::from_ptr_load/store/swap` on a raw pointer with a `raw_ptr::PointsTo<u64>` (not in m2v) | n/a |
| test_from_ptr_swap_uninit_agree | not portable | `PAtomicU64::from_ptr_load/store/swap` on a raw pointer with a `raw_ptr::PointsTo<u64>` (not in m2v) | n/a |
