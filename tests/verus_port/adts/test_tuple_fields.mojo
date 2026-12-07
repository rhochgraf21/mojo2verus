# verus-test: adts.rs::test_tuple_fields
# verus-expect: fail 5
# `a.0 = 19` -> `a[0] = 19`; `&mut p.0` -> passing the element to a `mut` argument. The shadowed `&mut`
# parameter of `test_local_requires_fail` is renamed `p0` (Mojo has no shadowing of arguments).
def test_field_assign():
    var a: Tuple[UInt64, UInt64] = (5, 20)
    a[0] = 19
    prove(a == (UInt64(19), UInt64(20)))


def test_field_assign_fail():
    var a: Tuple[UInt64, UInt64] = (5, 20)
    a[0] = 19
    prove(a == (UInt64(19), UInt64(20)))
    prove(False)  # FAILS


@requires(a == 5)
@ensures(a == 19)
def update_u64(mut a: UInt64):
    a = 19


def test_mut_ref(mut p: Tuple[UInt64, UInt64]):
    p[0] = 5
    p[1] = 20
    update_u64(p[0])
    prove(p == (UInt64(19), UInt64(20)))


def test_mut_ref_fails(mut p: Tuple[UInt64, UInt64]):
    p[0] = 5
    p[1] = 20
    update_u64(p[0])
    prove(p == (UInt64(19), UInt64(20)))
    prove(False)  # FAILS


def test_mut_ref_requires_fail(mut p: Tuple[UInt64, UInt64]):
    update_u64(p[0])  # FAILS


def test_local():
    var p = (UInt64(5), UInt64(20))
    update_u64(p[0])
    prove(p == (UInt64(19), UInt64(20)))


def test_local_fail():
    var p = (UInt64(5), UInt64(20))
    update_u64(p[0])
    prove(p == (UInt64(19), UInt64(20)))
    prove(False)  # FAILS


def test_local_requires_fail(mut p0: Tuple[UInt64, UInt64]):
    var p = (UInt64(6), UInt64(20))
    update_u64(p[0])  # FAILS
    prove(p == (UInt64(19), UInt64(20)))
