# verus-test: exec_termination.rs::mutually_recursive_exec_functions_need_decreases_clause
# verus-expect: reject
def dec1(i: UInt64):
    if i > 0:
        dec2(i, 100 * i)  # FAIL


@decreases(j, k)
def dec2(j: UInt64, k: UInt64):
    if k > 0:
        dec2(j, k - 1)
    if j > 0:
        dec2(j - 1, 100 * j + k)
        dec1(j - 1)
