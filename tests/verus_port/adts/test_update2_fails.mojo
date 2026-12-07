# verus-test: adts.rs::test_update2_fails
# verus-expect: fail 1
# Mojo has no struct update syntax: `S2 { v: 23, .. s2 }` -> `S2(u=s2.u, v=23)`, with the base evaluated once.
# `g` has no ensures, but mojo2verus gives pure functions a spec twin; see MANIFEST.
@fieldwise_init
struct S2(Copyable):
    var u: UInt64
    var v: UInt64


def g() -> S2:
    return S2(u=100, v=200)


def test_update():
    var base = g()
    var s3 = S2(u=base.u, v=1 + 22)
    prove(s3.u == 100)  # FAILS
    prove(s3.v == 23)
