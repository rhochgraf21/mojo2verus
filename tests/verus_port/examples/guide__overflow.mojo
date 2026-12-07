# verus-test: examples/guide/overflow.rs
# verus-expect: ok
# Partial port: compute_sum_runtime_check uses u64::checked_add, which Mojo's integers lack.
@requires(x < 1000000 and y < 1000000)
@ensures(result == x + y)
def compute_sum_limited(x: UInt64, y: UInt64) -> UInt64:
    return x + y


def main():
    pass
