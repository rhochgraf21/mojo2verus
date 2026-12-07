# verus-test: impl.rs::test_resolve_self_ty
# verus-expect: ok
# Methods taking `self` by value -> `var self`; `equal(self, s)` -> `==` in specs (structural).
@fieldwise_init
struct Foo[V: Copyable & Deinitable](Copyable):
    var x: Self.V

    @ensures(self == result)
    def bar(var self) -> Self:
        return self^

    @ensures(self == result)
    def bar2(var self) -> Self:
        return Self.bar(self^)
