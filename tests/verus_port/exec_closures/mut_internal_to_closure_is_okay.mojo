# verus-test: exec_closures.rs::mut_internal_to_closure_is_okay
# verus-expect: ok
def test1():
    var a = 5

    def f(t: UInt8):
        var a = 16
        a = 7

    f(7)
