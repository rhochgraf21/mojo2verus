# verus-test: exec_closures.rs::test_ensures_fail_return_stmt_0_args
# verus-expect: fail 1
# `uninterp spec fn goo() -> bool` is an opaque spec function that is never revealed (Mojo has no
# uninterpreted spec functions; an opaque body is invisible to every proof here).
@spec
@opaque
def goo() -> Bool:
    return True


def testfn():
    @ensures(goo())  # FAILS
    def f():
        return
