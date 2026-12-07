# verus-test: mut_refs_old.rs::mutable_param_used_in_decreases
# verus-expect: fail 1
@decreases(x)
def test(mut x: UInt64):
    x = 200
    var a: UInt64 = 0
    test(a)  # FAILS
