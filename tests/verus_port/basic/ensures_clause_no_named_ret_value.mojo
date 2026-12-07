# verus-test: basic.rs::ensures_clause_no_named_ret_value
# verus-expect: fail 1
@ensures(0 == 1)  # FAILS
def test() -> UInt8:
    return 1
