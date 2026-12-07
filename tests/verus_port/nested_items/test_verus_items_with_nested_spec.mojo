# verus-test: nested_items.rs::test_verus_items_with_nested_spec
# verus-expect: ok
# Nested `const fn`/`fn` items with `ensures` -> nested `def`s with `@ensures`; nested `const C` -> local
# `comptime C`.
def test():
    @ensures(result == i // 2)
    def f1(i: UInt64) -> UInt64:
        return i // 2

    @ensures(result == i // 2)
    def f2(i: UInt64) -> UInt64:
        return i // 2

    comptime C: UInt64 = 4 + 5

    var x = f1(10)
    var y = f2(10)
    var z = C
    prove(x == 5)
    prove(y == 5)
    prove(z == 9)
