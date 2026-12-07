# verus-test: adts.rs::trigger_on_unchanged_fields
# verus-expect: ok
# `Vec<usize>` -> `List[UInt]`; `&mut S` -> `mut s: S`; `foo(&mut s.x2)` -> `foo(s.x2)`.
@fieldwise_init
struct S(Copyable):
    var x1: UInt
    var x2: UInt
    var x3: UInt
    var x4: List[UInt]


def foo(mut u: UInt):
    pass


def test1(mut s: S):
    assume(forall(Int, lambda i: implies(0 <= i and i < len(s.x4), trigger(s.x4[i]) == 3)))
    s.x2 = 5
    prove(forall(Int, lambda i: implies(0 <= i and i < len(s.x4), trigger(s.x4[i]) == 3)))


def test2(mut s: S):
    assume(forall(Int, lambda i: implies(0 <= i and i < len(s.x4), trigger(s.x4[i]) == 3)))
    foo(s.x2)
    prove(forall(Int, lambda i: implies(0 <= i and i < len(s.x4), trigger(s.x4[i]) == 3)))
