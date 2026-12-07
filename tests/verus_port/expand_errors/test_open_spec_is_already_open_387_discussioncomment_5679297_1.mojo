# verus-test: expand_errors.rs::test_open_spec_is_already_open_387_discussioncomment_5679297_1
# verus-expect: fail 1
# `--expand-errors` note text ("function is uninterpreted") is not compared. `spec fn maybe() -> bool;`
# -> `@spec @trusted` bodyless def; `Set<nat>` -> `Set[UInt]`.
@spec
@trusted
def maybe() -> Bool:
    ...


@proof
def test(s: Set[UInt]):
    prove(maybe())  # FAILS
