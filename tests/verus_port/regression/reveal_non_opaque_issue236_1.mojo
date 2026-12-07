# verus-test: regression.rs::reveal_non_opaque_issue236_1
# verus-expect: fail 1
# `hide(is_true)` at the start of the body -> `is_true` declared @opaque (Mojo has no `hide` statement).
@spec
@opaque
def is_true(a: Bool) -> Bool:
    return a


@proof
def foo():
    prove(is_true(True))  # FAILS
    reveal(is_true)
