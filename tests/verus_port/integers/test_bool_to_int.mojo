# verus-test: integers.rs::test_bool_to_int
# verus-expect: ok
# `b as usize` -> `UInt(b)`, `b as int` -> `Int(b)` (0/1).
def test1():
    prove(UInt(True) == 1)
    prove(UInt(False) == 0)
    prove(Int(False) == 0)
