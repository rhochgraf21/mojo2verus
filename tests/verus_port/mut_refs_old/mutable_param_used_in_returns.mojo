# verus-test: mut_refs_old.rs::mutable_param_used_in_returns
# verus-expect: fail 1
# `returns e` -> `@ensures(result == e)`.
@requires(x < 100)
@ensures(result == old(x))
def test_returns_fails(mut x: UInt64) -> UInt64:
    var j = x
    x += 1
    return j + 1  # FAILS


@requires(x < 100)
@ensures(result == old(x))
def test_returns(mut x: UInt64) -> UInt64:
    var j = x
    x += 1
    return j
