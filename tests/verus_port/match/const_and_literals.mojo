# verus-test: match.rs::const_and_literals
# verus-expect: ok
# Constant patterns `I =>` -> value patterns `case == I:`; negative literal patterns -> `case == -16:`
# (Mojo rejects `case -16:`); match expressions in spec fns -> match statements with `return`s.
@spec
def m_bool_lit(x: Bool) -> UInt64:
    match x:
        case True:
            return 0
        case t:
            return 20


@proof
def test():
    prove(m_bool_lit(True) == 0)
    prove(m_bool_lit(False) == 20)


comptime I: UInt64 = 20


@spec
def m_int_const(x: UInt64) -> UInt64:
    match x:
        case == I:
            return 0
        case t:
            return t


@proof
def test2():
    prove(m_int_const(20) == 0)
    prove(m_int_const(19) == 19)


def test3(x: Int64):
    var z: Int64
    match x:
        case 7:
            z = 0
        case == -16:
            z = 1
        case t:
            z = t

    prove(implies(x == 7, z == 0))
    prove(implies(x == -16, z == 1))
    prove(implies(x != 7 and x != -16, z == x))


def test4(x: UInt64):
    var z: UInt64
    match x:
        case == I:
            z = 0
        case t:
            z = t

    prove(implies(x == I, z == 0))
    prove(implies(x == 20, z == 0))
    prove(implies(x != 20, z == x))
