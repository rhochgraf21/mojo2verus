# verus-test: regression.rs::reveal_non_opaque_issue236_2
# verus-expect: ok
# `hide(is_true)` at the start of the body -> `is_true` declared @opaque (Mojo has no `hide` statement).
@spec
@opaque
def is_true(a: Bool) -> Bool:
    return a


@proof
def foo():
    reveal(is_true)
    prove(is_true(True))
