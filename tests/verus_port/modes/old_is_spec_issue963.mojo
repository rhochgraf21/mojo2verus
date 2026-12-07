# verus-test: modes.rs::old_is_spec_issue963
# verus-expect: reject
# `proof fn g(tracked m: &X)` -> `def g(m: X)`; `proof fn f(tracked m: &mut X)` -> `def f(mut m: X)`;
# `g(&*old(m))` -> `g(old(m))`: `old(m)` is a spec value, so it cannot be passed as a tracked token.
@ghost
struct X(Movable):
    def __init__(out self):
        pass


@proof
def g(m: X):
    pass


@proof
def f(mut m: X):
    g(old(m))
