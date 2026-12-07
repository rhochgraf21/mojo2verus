# verus-test: adts.rs::test_update1
# verus-expect: ok
# Mojo has no struct update syntax: `S2 { v: 23, .. s2 }` -> `S2(u=s2.u, v=23)`, with the base evaluated once.
@fieldwise_init
struct S2(Copyable):
    var u: UInt64
    var v: UInt64


def test_update():
    var s2 = S2(u=10, v=20)
    var s3 = S2(u=s2.u, v=23)
    prove(s3.u == 10)
    prove(s3.v == 23)
