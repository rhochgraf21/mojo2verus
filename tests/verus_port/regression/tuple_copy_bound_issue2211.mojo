# verus-test: regression.rs::tuple_copy_bound_issue2211
# verus-expect: ok
# Partial port: `T: Copy` is `ImplicitlyCopyable`; the tuple-of-references call has no Mojo counterpart.
def requires_copy[T: ImplicitlyCopyable](i: T):
    pass


def copy_fails():
    var a: UInt8 = 5
    var b: UInt8 = 5
    requires_copy((a, b))
