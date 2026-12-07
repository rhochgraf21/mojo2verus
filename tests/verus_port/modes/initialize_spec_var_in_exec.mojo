# verus-test: modes.rs::initialize_spec_var_in_exec
# verus-expect: ok
# `let ghost b = false;` -> `var b = ghost(False)`.
def myfun():
    var b = ghost(False)
