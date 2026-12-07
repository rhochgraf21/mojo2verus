# expand_errors.rs

17 cases: 14 ported, 3 not portable; 13/14 ported verdicts match Verus.

All cases run with `--expand-errors`; `assert_expand_fails(e, n)` checks exactly one verification error at the
`// FAILS` line plus `n` EXPAND-ERRORS note spans. The ports compare only the verification verdict (`fail 1`);
the expand-errors notes have no mojo2verus counterpart. `enum Message { Quit(bool), Move { x: i32, y: i32 }, Write(bool) }`
-> `Variant[Quit, Move, Write]` with one struct per variant; spec `match` -> `isa`/`[]` if-chains.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1_expand_error | ported | | yes (fail 1) |
| test2_expand_error | ported | | yes (fail 1) |
| test3_expand_requires | ported | the failing call of a proof fn -> `use_lemma(...)` | yes (fail 1) |
| test4_expand_ensures | ported | proof fn returning a `Message` with a reassigned ghost local | yes (fail 1) |
| test5_expand_forall | not portable | `#[ignore]`d upstream | n/a |
| test6_expand_forall | ported | | yes (fail 1) |
| test7_local_reveal | ported | `assert_by(true, {reveal(f);})` -> `prove(True, by=reveal(f))` | yes (fail 1) |
| test8_ensures_reveal | ported | | yes (fail 1) |
| test9_assume_conjunct | ported | | yes (fail 1) |
| test10_expand_forall_assume | not portable | `#[ignore]`d upstream | n/a |
| test11_traits_ensures | ported | `impl T for u64` -> struct `U64`; static spec/proof trait methods | yes (fail 1) |
| assoc_types_issue952 | not portable | trait type parameters (`trait D<E>`) and associated types in an impl's trait arguments (`impl<E> D<E::O> for E where E: N`) | n/a |
| unboxing_and_negation_issue788 | ported | GAP (design: monomorphization): the generic proof fn `test[T: Tr]` is never instantiated, so it is never emitted or checked | no (expect fail 1, got ok) |
| test_open_spec_is_already_open_387_discussioncomment_5679297_1 | ported | uninterpreted `spec fn maybe()` -> `@spec @trusted` bodyless def; note text not compared | yes (fail 1) |
| test_open_spec_is_already_open_387_discussioncomment_5679297_2 | ported | `mod X` omitted (no inline modules in Mojo); `_temp: ()` field dropped | yes (fail 1) |
| test_requires_resolved_trait_fn | ported | `mod X` omitted; `_temp: ()` field dropped | yes (fail 1) |
| test_forall_requiring_type_invariants | ported | | yes (fail 1) |
