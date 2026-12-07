# verus-test: erase.rs::test_regression_78
# verus-expect: ok
# Partial: `proof fn f1<T>(t: Ghost<Option<T>>)` is omitted (`Ghost<..>` wrapper types have no Mojo
# counterpart); the spec fn `f2` is ported (`Option<usize>` -> `Optional[UInt]`).
@spec
def f2() -> Bool:
    var x: Optional[UInt] = None
    return x is None
