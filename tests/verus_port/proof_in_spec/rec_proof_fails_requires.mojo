# verus-test: proof_in_spec.rs::rec_proof_fails_requires
# verus-expect: fail 1
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
# `uninterp spec fn` -> `@spec @trusted` bodyless def; `admit()` -> `assume(False)`.
@spec
@trusted
def one() -> int:
    ...


@proof
@requires(False)
@ensures(one() == 1)
def is_one():
    assume(False)


@spec
@decreases(i)
def f(i: int) -> int:
    if i <= 0:
        return 0
    else:
        use_lemma(is_one())  # FAILS
        return 1 + f(i - one())
