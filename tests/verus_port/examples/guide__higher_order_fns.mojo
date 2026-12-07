# verus-test: examples/guide/higher_order_fns.rs
# verus-expect: fail 1
# expect-failures: in module X, higher_order_fn calls f(50) without knowing f's precondition.
# The three modules X/Y/Z become name prefixes. `call_requires(f, (x,))` is `f.requires(x)` and
# `call_ensures(f, (x,), y)` is `y == f(x)` (Mojo specs name a function argument's result).
@requires(0 <= x and x < 128)
@ensures(result == 2 * x)
def x_double(x: UInt8) -> UInt8:
    return 2 * x


def x_higher_order_fn(f: Some[def(UInt8) -> UInt8]) -> UInt8:
    return f(50)  # FAILS


def x_test():
    _ = x_higher_order_fn(x_double)


@requires(0 <= x and x < 128)
@ensures(result == 2 * x)
def y_double(x: UInt8) -> UInt8:
    return 2 * x


@requires(f.requires(50))
def y_higher_order_fn(f: Some[def(UInt8) -> UInt8]) -> UInt8:
    return f(50)


def y_test():
    _ = y_higher_order_fn(y_double)


@requires(0 <= x and x < 128)
@ensures(result == 2 * x)
def z_double(x: UInt8) -> UInt8:
    return 2 * x


@requires(f.requires(50))
@requires(forall(UInt8, lambda x: implies(f.requires(x), f(x) % 2 == 0)))
@ensures(result % 2 == 0)
def z_higher_order_fn(f: Some[def(UInt8) -> UInt8]) -> UInt8:
    var ret = f(50)
    return ret


def z_test():
    _ = z_higher_order_fn(z_double)


@partial
@requires(forall(int, lambda i: implies(0 <= i and i < len(v), f.requires(v[i]))))
@ensures(len(result) == len(v))
@ensures(forall(int, lambda i: implies(0 <= i and i < len(v), trigger(result[i]) == f(v[i]))))
def vec_map[T: Copyable & Deinitable, U: Copyable & Deinitable](v: List[T], f: Some[def(T) -> U]) -> List[U]:
    var result: List[U] = []
    var j = 0
    while j < len(v):
        invariant(forall(int, lambda i: implies(0 <= i and i < len(v), f.requires(v[i]))))
        invariant(0 <= j and j <= len(v))
        invariant(j == len(result))
        invariant(forall(int, lambda i: implies(0 <= i and i < j, trigger(result[i]) == f(v[i]))))
        result.append(f(v[j].copy()))
        j += 1
    return result^


@requires(0 <= x and x < 128)
@ensures(result == 2 * x)
def double(x: UInt8) -> UInt8:
    return 2 * x


def test_vec_map():
    var v: List[UInt8] = []
    v.append(0)
    v.append(10)
    v.append(20)
    var w = vec_map[UInt8, UInt8](v, double)
    prove(w[2] == 40)


def test_vec_map_with_closure():
    @requires(0 <= x and x < 128)
    @ensures(result == 2 * x)
    def double_c(x: UInt8) -> UInt8:
        return 2 * x

    prove(forall(UInt8, lambda x: implies(0 <= x and x < 128, double_c.requires(x))))
    prove(forall(UInt8, lambda x: implies(double_c.requires(x), double_c(x) == 2 * x)))
    var v: List[UInt8] = []
    v.append(0)
    v.append(10)
    v.append(20)
    var w = vec_map[UInt8, UInt8](v, double_c)
    prove(w[2] == 40)


def example_closure_capture():
    var x: UInt8 = 20

    def f() {x} -> UInt8:
        prove(x == 20)
        return x


def main():
    pass
