# verus-test: assert_forall_by.rs::test_scope
# verus-expect: ok
# `assert forall|i: int| f(i) by {}` (empty body) is `prove(forall(Int, lambda i: f(i)))`.
@spec
def f(j: int) -> Bool:
    return True


def scope(b: Bool, i: UInt64):
    if b:
        var i = 5
        prove(forall(Int, lambda i: f(i)))
        prove(forall(Int, lambda j: f(j)))
    else:
        var i = 6
        prove(forall(Int, lambda i: f(i)))
        prove(forall(Int, lambda j: f(j)))
