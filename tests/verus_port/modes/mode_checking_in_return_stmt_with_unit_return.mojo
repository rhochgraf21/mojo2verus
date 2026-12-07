# verus-test: modes.rs::mode_checking_in_return_stmt_with_unit_return
# verus-expect: reject
# `struct X {}` -> an empty `@ghost` token struct; `proof fn takes_tracked(tracked x: X)` ->
# `@proof def takes_tracked(var x: X)`; `spec fn make_ghost_x() -> X` -> `@spec def`. A spec value
# cannot be passed as a tracked token. `return ({ takes_tracked(...); })` -> the call, then `return`.
@ghost
struct X(Movable):
    def __init__(out self):
        pass


@proof
def takes_tracked(var x: X):
    pass


@spec
def make_ghost_x() -> X:
    return X()


@proof
def foo():
    var x = X()
    takes_tracked(make_ghost_x())
    return
