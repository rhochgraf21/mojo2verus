# verus-test: nested_items.rs::test_verus_items_without_nested_spec
# verus-expect: fail 1
# Nested `const fn`/`fn` items -> nested `def`s (Mojo closures without captures); nested `const C` -> local
# `comptime C`. Rust `/` on u64 -> `//` (same for unsigned).
def test():
    def f1(i: UInt64) -> UInt64:
        return i // 2

    def f2(i: UInt64) -> UInt64:
        return i // 2

    comptime C: UInt64 = 4 + 5

    var x = f1(10)
    var y = f2(10)
    var z = C
    prove(z == 9)
    prove(y == 5)  # FAILS
