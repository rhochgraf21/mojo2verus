# verus-test: std.rs::derive_copy_external_by_default
# verus-expect: ok
# `#[derive(Clone, Copy)]` is conformance to `ImplicitlyCopyable`.
@fieldwise_init
struct X(Copyable, ImplicitlyCopyable):
    var u: UInt64


def test(x: X):
    var a = x
    var b = x
