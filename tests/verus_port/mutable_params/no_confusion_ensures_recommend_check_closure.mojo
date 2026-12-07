# verus-test: mutable_params.rs::no_confusion_ensures_recommend_check_closure
# verus-expect: fail
@spec
@recommends(x == 2)
def rec(x: UInt64) -> Bool:
    return False


def test_ens():
    @ensures(rec(x))
    def r(var x: UInt64):
        x = 2
