# sets.rs

10 cases: 2 ported (1 verdict matches, vacuously: see test_len_fails), 8 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_len | ported | generic `Set<A>` -> `Set[A]` with `A: KeyElement`; verdict matches only VACUOUSLY: the generic proof fn is never instantiated, so mojo2verus emits nothing for it (see test_len_fails) | yes (vacuous) |
| test_len_fails | ported | **UNSOUND-LOOKING**: expect fail 1, got ok; the uninstantiated generic `@proof def test_len[A: KeyElement]` is dropped by monomorphization and the file reports "verified" without checking the failing `prove` | no |
| test1 | not portable | `ISet` (infinite spec sets: `ISet::new` with a closure, `filter`, `map`, `assert forall .. by`); Mojo Sets are finite | n/a |
| test1_fails1 | not portable | `ISet` and a spec fn taking `spec_fn` closure | n/a |
| test_choose_assert_witness | not portable | `ISet::new(|x| f(x))` over all ints (infinite set) and `s.choose()` | n/a |
| test_choose_fails_witness | not portable | `ISet::new` infinite set | n/a |
| test_iset_fold | not portable | `ISet` / `fold` with spec closures, broadcast fold lemmas | n/a |
| test_set_fold | not portable | `Set::fold`, `to_iset`, `iset!` | n/a |
| test_map_by | not portable | generic `Set<A>` `map`/`map_by` with `spec_fn` arguments | n/a |
| test_set_build | not portable | `set_build!` macro, `ISet`, `congruent`, tuple-typed set comprehensions over all u8/int | n/a |
