# verus-test: regression.rs::reveal_with_fuel_non_opaque_non_recursive_issue236_373_fail
# verus-expect: reject
@spec
def is_true(a: Bool) -> Bool:
    return a


@proof
def foo():
    reveal_with_fuel(is_true, 2)
