# verus-test: regression.rs::let_with_parens_issue_260
# verus-expect: fail 1
# `let (x): usize = 0;` is a plain typed declaration.
def f():
    var x: UInt = 0
    prove(x == 0)


def g():
    var x: UInt = 0
    prove(x == 1)  # FAILS
