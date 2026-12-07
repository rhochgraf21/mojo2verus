# verus-test: mutable_params.rs::no_confusion_ensures_recommend_check
# verus-expect: fail
@spec
@recommends(x == 2)
def rec(x: int) -> Bool:
    return False


@proof
@ensures(rec(x))
def test_ens(var x: int):
    x = 2
