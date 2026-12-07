# verus-test: modes.rs::let_tracked_wildcard_in_exec
# verus-expect: fail 1
# `struct X {}` returned as `tracked res: X` -> an empty `@ghost` token struct. `proof fn stuff() ->
# (tracked res: X)` -> `def stuff() -> X` (a function returning a token: `@proof` functions are erased
# and cannot be called from exec code); `let tracked _ = stuff();` -> `_ = stuff()`.
@ghost
struct X(Movable):
    def __init__(out self):
        pass


@requires(False)
def stuff() -> X:
    return X()


def test_r():
    _ = stuff()  # FAILS
