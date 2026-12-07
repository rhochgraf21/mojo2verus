# verus-test: traits.rs::test_supported_3
# verus-expect: ok
trait T1:
    pass


struct S2[A: T1 & Movable & Deinitable]:
    var a: Self.A
