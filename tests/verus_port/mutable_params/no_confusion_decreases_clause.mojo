# verus-test: mutable_params.rs::no_confusion_decreases_clause
# verus-expect: fail 1
@decreases(x)
def test(var x: UInt64):
    x = 30
    test(20)  # FAILS
