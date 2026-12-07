# verus-test: std.rs::vec_deref_mut
# verus-expect: fail 3
# `&mut a` / `&mut *a` as `&mut [u64]` is a mutable `Span(a)`; `(*a)[1] = 20` is `a[1] = 20`;
# `a@ == seq![10, 2]` is the deep list equality `a == [10, 2]`.
def test_implicit_via_adjustment():
    var a: List[UInt64] = [1, 2]
    var b = Span(a)
    b[0] = 10
    prove(a == [10, 2])


def test_overloaded_star_operator():
    var a: List[UInt64] = [1, 2]
    var b = Span(a)
    b[0] = 10
    prove(a == [10, 2])


def test_overloaded_star_operator2():
    var a: List[UInt64] = [1, 2]
    a[1] = 20
    prove(a == [1, 20])


def fails_implicit_via_adjustment():
    var a: List[UInt64] = [1, 2]
    var b = Span(a)
    b[0] = 10
    prove(a == [10, 2])
    prove(False)  # FAILS


def fails_overloaded_star_operator():
    var a: List[UInt64] = [1, 2]
    var b = Span(a)
    b[0] = 10
    prove(a == [10, 2])
    prove(False)  # FAILS


def fails_overloaded_star_operator2():
    var a: List[UInt64] = [1, 2]
    a[1] = 20
    prove(a == [1, 20])
    prove(False)  # FAILS
