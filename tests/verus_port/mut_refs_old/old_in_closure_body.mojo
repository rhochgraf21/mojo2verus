# verus-test: mut_refs_old.rs::old_in_closure_body
# verus-expect: fail 2
# Closures -> nested `def`s; `x: (&mut u64, &mut u64)` -> two `mut` arguments `x0`, `x1`.
def test():
    @requires(x == 0)
    def clos(mut x: UInt64):
        x = 5
        prove(x == 5)
        prove(old(x) == 0)


def test_fail():
    @requires(x == 0)
    def clos(mut x: UInt64):
        x = 5
        prove(x == 5)
        prove(old(x) == 0)
        prove(False)  # FAILS


def test_field():
    @requires(x0 == 0)
    def clos(mut x0: UInt64, mut x1: UInt64):
        x0 = 5
        prove(x0 == 5)
        prove(old(x0) == 0)


def test_field_fail():
    @requires(x0 == 0)
    def clos(mut x0: UInt64, mut x1: UInt64):
        x0 = 5
        prove(x0 == 5)
        prove(old(x0) == 0)
        prove(False)  # FAILS
