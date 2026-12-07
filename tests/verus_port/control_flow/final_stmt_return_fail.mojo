# verus-test: control_flow.rs::final_stmt_return_fail
# verus-expect: fail 1
@ensures(result == 6)
def test_final_stmt_return() -> UInt8:
    return 5  # FAILS
