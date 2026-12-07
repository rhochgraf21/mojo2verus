# verus-test: modes.rs::declare_spec_var_in_exec
# verus-expect: ok
# `let ghost mut b; proof { b = false; }` -> `var b: Bool` then `b = ghost(False)`.
def myfun():
    var b: Bool
    b = ghost(False)
