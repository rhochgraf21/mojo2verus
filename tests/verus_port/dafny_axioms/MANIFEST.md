# dafny_axioms.rs

3 cases: 3 ported, 0 not portable; 3/3 ported verdicts match Verus — but only VACUOUSLY.

`Set<A>` -> `Set[A]` (Mojo sets are finite, so `requires s.finite()` is dropped); `s.insert(a)` -> `s | {a}`,
`s.remove(a)` -> `s - {a}`, `s.contains(a)` -> `a in s`.

GAP (design: monomorphization): the lemmas are generic (`[A: KeyElement]`) and never instantiated, so
mojo2verus emits and checks nothing ("ok" without verifying). Instantiating them at `Int` (checked outside the
port) shows a second GAP (missing): spec set union/difference are rejected
("`|` on Set[Int] and Set[int] in a spec", "`-` on Set[Int] and Set[int]").

| case | status | reason / notes | verdict match |
|---|---|---|---|
| set_axiom_01 | ported | vacuous (uninstantiated generic); spec `s \| {a}` unsupported when instantiated | yes (ok), vacuous |
| set_axiom_02 | ported | as above | yes (ok), vacuous |
| set_axiom_03 | ported | as above (`s - {a}`) | yes (ok), vacuous |
