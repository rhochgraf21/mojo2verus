# verus-test: loops_no_spinoff.rs::boxed_args_are_havoced_regression_340
# verus-expect: fail 3
# Mod::X<T> with a private field and a closed `view` -> struct X with field t (the view is x.t);
# the mutators have no specs, so the loop havocs x.
@fieldwise_init
struct X(Copyable, Movable):
    var t: UInt64

    def some_mutator(mut self):
        pass


@ensures(result.t == t)
def new_x(t: UInt64) -> X:
    return X(t)


def some_mutator(mut x: X):
    pass


@partial
def test1():
    var x = new_x(5)
    prove(x.t == 5)
    var i = 0
    while i < 5:
        x.some_mutator()
        i = i + 1
    prove(x.t == 5)  # FAILS


@partial
def test2():
    var x = new_x(5)
    prove(x.t == 5)
    var i = 0
    while i < 5:
        some_mutator(x)
        i = i + 1
    prove(x.t == 5)  # FAILS


@partial
def test3():
    var v: List[UInt64] = []
    var i = 0
    while i < 5:
        invariant(len(v) == i)
        v.append(7)
        i = i + 1
    prove(len(v) == 0)  # FAILS
