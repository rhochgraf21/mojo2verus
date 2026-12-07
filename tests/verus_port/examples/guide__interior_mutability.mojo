# verus-test: examples/guide/interior_mutability.rs
# verus-expect: ok
# Partial port: memoized_computation and its InvCell/Predicate invariant are omitted (interior
# mutability with a cell invariant has no Mojo counterpart).
@spec
def result_of_computation() -> UInt64:
    return 2


@ensures(result == result_of_computation())
def expensive_computation() -> UInt64:
    return 1 + 1


def main():
    pass
