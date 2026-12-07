# verus-test: triggers.rs::test_spec_index_trigger_regression_262
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
# `s: Seq<nat>` is a `List[nat]` parameter of a proof function.
@spec
@trusted
def foo(a: nat) -> Bool:
    ...


@proof
@requires(len(s) == 10)
@requires(forall(nat, lambda r: foo(r) and 0 < trigger(s[r])))
def f(s: List[nat]):
    prove(0 < s[3])
