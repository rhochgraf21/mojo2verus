# verus-test: return.rs::regression_215
# verus-expect: ok
# `return ()` -> `return` (Mojo has no unit value literal).
def f():
    return
