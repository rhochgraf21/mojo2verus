# verus-test: integers.rs::test4
# verus-expect: ok
# proof-fn `let`s -> ghost locals (type annotations dropped: `int`/`nat`/`bool` are inferred; spec ints are mathematical); `i as u64` -> `UInt64(i)`; `as int` casts are implicit in specs.
@proof
def typing(u: UInt64, i: int, n: nat) -> int:
    var u2 = ghost(UInt64(i))
    var i2 = ghost(u)
    var i3 = ghost(u)
    var i5 = ghost(n)
    var n3 = ghost(10)
    var i6 = ghost(-10)
    var x = ghost(2 + 2)
    var b1 = ghost(u <= i)  # implicit coercion ok
    var b2 = ghost(i <= u)  # implicit coercion ok
    var b3 = ghost(u <= i + 1)  # implicit coercion ok
    var b4 = ghost(i + 1 <= u)  # implicit coercion ok
    prove(n3 + i6 == 0)  # implicit coercion ok
    prove(i6 + n3 == 0)  # implicit coercion ok
    prove(n3 > i6)  # implicit coercion ok
    prove(i6 < n3)  # implicit coercion ok
    return x
