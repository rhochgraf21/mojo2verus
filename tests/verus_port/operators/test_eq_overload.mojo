# verus-test: operators.rs::test_eq_overload
# verus-expect: ok
# `impl PartialEq` with an ensures -> `__eq__` with @ensures; the PartialEqSpecImpl (obeys_eq_spec
# false) has no Mojo counterpart and is dropped (it only says the eq is not the spec eq).
@fieldwise_init
struct S(Copyable, Movable):
    var a: UInt8
    var b: UInt
    var c: Bool

    @ensures(not result)
    def __eq__(self, other: S) -> Bool:
        return False


def test(s1: S, s2: S):
    var c1 = s1 == s2
    prove(not c1)
    var c2 = s1.__eq__(s2)
    prove(not c2)
