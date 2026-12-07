# verus-test: basic.rs::test_spec_fn
# verus-expect: fail 1
# `hide(f2)` at the start of the only function that uses f2 -> f2 declared @opaque.
# exec fn with `int` params -> @proof def.
@spec
def f1(i: int, j: int) -> Bool:
    return i <= j


@spec
@opaque
def f2(i: int, j: int) -> Bool:
    var x = i
    var y = j
    return x < y


@spec
@opaque
def f3(i: int, j: int) -> Bool:
    return f1(j, i)


@proof
def test_spec_fn(a: int, b: int):
    assume(f2(a, b))
    reveal(f2)
    prove(f1(a, b))

    reveal(f3)
    prove(f3(b, a))
    prove(f3(a, b))  # FAILS
