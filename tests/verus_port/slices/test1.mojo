# verus-test: slices.rs::test1
# verus-expect: fail 7
# `&[T]` is an immutable `List[T]` argument, `&mut [T]` a `mut` one; `x@.len()` is `len(x)`;
# `*slice_index_get(x, i)` (vstd's explicit index function) is `x.__getitem__(i)`; `x[i]` is `x[i]`;
# `&x[0]` is `ref t = x[0]`; `x.as_slice()` is `x` itself; `is_empty()` is `not x`.
@requires(len(x) == 2 and x[0] == 19)
def foo(x: List[UInt64]):
    var t = x.__getitem__(0)
    prove(t == 19)


@requires(len(x) == 2 and x[0] == 19)
def foo_index(x: List[UInt64]):
    var t = x[0]
    prove(t == 19)


@requires(len(x) == 2 and x[0] == 19)
def foo2(x: List[UInt64]):
    foo(x)


def foo3(x: List[UInt64]):
    var t = x.__getitem__(0)  # FAILS


def foo3_index(x: List[UInt64]):
    var t = x[0]  # FAILS


# Generics

@requires(len(x) == 2 and x[0] == x[1])
def foo_generic[T: Copyable](x: List[T]):
    ref t = x.__getitem__(0)
    prove(t == x[1])


@requires(len(x) == 2 and x[0] == x[1])
def foo_generic_index[T: Copyable](x: List[T]):
    ref t = x[0]
    prove(t == x[1])


@requires(len(x) == 2 and x[0] == x[1])
def foo_generic2[T: Copyable](x: List[T]):
    foo_generic(x)


def foo_generic3[T: Copyable](x: List[T]):
    ref t = x.__getitem__(0)  # FAILS


def foo_generic3_index[T: Copyable](x: List[T]):
    ref t = x[0]  # FAILS


@requires(len(x) == 2 and x[0] == 19 and x[1] == 19)
def foo_generic4(x: List[UInt64]):
    foo_generic(x)


@requires(len(x) == 3)
def test_set(mut x: List[UInt64]):
    x[0] = 5
    x[1] = 20
    prove(x[0] == 5)
    prove(x[1] == 20)
    prove(False)  # FAILS


@requires(len(x) == 3)
def test_set_1(mut x: List[UInt64]):
    x[0] = 5
    x[1] = 20
    prove(x[0] == 5)
    prove(x[1] == 20)
    prove(False)  # FAILS


def test_set3(mut x: List[UInt64]):
    x[0] = 5  # FAILS


@requires(len(x) == 0)
@requires(len(y) > 0)
def test_is_empty[T: Copyable](x: List[T], y: List[T]):
    prove(not x)
    prove(not (not y))
    var xb = not x
    var yb = not y
    prove(xb)
    prove(not yb)
