# verus-test: examples/syntax.rs
# verus-expect: ok
# Partial port of the syntax tour. Kept: function modes and contracts, lexicographic decreases,
# opaque/reveal, assert-by provers, quantifiers and triggers, conjunction/implication operators,
# chained comparisons, views, ghost variables, and the trait default-method example (exec part).
# Omitted (no Mojo counterpart): open/closed visibility (all spec fns here are plain @spec), proof
# blocks inside spec functions, `decreases .. when .. via` / `recommends .. via`, `assert forall .. by`
# with reveal, choose, tracked variables and structs, Ghost/Tracked wrappers and patterns,
# `&mut` tracked params, spec(checked), uninterpreted spec functions, proof functions in traits,
# enums with spec-typed payloads (`is`, `->`, `matches`), `has` on Set/Multiset, broadcast use,
# and assume_specification for external items.
# `mul(x, z)` on u32 is the truncated product `UInt32(x * z)`; `a <== b` is `implies(b, a)`.
@requires(x < 100 and y < 100)
@ensures(result < 200)
def my_exec_fun(x: UInt32, y: UInt32) -> UInt32:
    return x + y


@proof
@requires(x < 100 and y < 100)
@ensures(result < 200)
def my_proof_fun(x: int, y: int) -> int:
    return x + y


@spec
@recommends(x < 100 and y < 100)
def my_spec_fun(x: int, y: int) -> int:
    return x + y


@requires(x < 100 and y < 100)
def test_my_funs(x: UInt32, y: UInt32):
    var u = ghost(my_spec_fun(x, y))
    use_lemma(my_proof_fun(u // 2, y))


@spec
def my_pub_spec_fun1(x: int, y: int) -> int:
    return x // 2 + y // 2


@spec
def my_pub_spec_fun4(x: int, y: int) -> int:
    return x // 2 + y // 2


@spec
def my_pub_spec_fun5(x: int, y: int) -> int:
    return x // 2 + y // 2


@requires(0 < x and x < 100 and y < 100 - x)
@decreases(x)
def test_rec(x: UInt64, y: UInt64):
    if x > 1:
        test_rec(x - 1, y + 1)


@spec
@decreases(x, y)
def test_rec2(x: int, y: int) -> int:
    if y > 0:
        return 1 + test_rec2(x, y - 1)
    elif x > 0:
        return 2 + test_rec2(x - 1, 100)
    return 3


@requires(a < 100 and b < 100)
def test_my_funs2(a: UInt32, b: UInt32):
    var s = a + b
    var u = ghost(a + b)
    use_lemma(my_proof_fun(u // 2, b))


@spec
@opaque
def f1(i: int) -> int:
    return i + 1


def assert_by_test():
    # `assert(..) by { reveal(f1); }`: Mojo's reveal is not block-scoped, which does not change
    # the verdict here.
    reveal(f1)
    prove(f1(3) > 3)
    prove(f1(3) > 3)


def assert_by_provers(x: UInt32):
    prove(x ^ x == 0, by=bit_vector)
    prove(implies(2 <= x and x < 10, x * x > x), by=nonlinear)


@proof
@nonlinear
@requires(x <= x_bound and y <= y_bound and 0 <= x and 0 <= y)
@ensures(x * y <= x_bound * y_bound)
def lemma_mul_upper_bound(x: int, x_bound: int, y: int, y_bound: int):
    pass


@proof
@requires(x <= 0xFFFF and y <= 0xFFFF and z <= 0xFFFF)
def test5_bound_checking(x: UInt32, y: UInt32, z: UInt32):
    # the assert-by body's two assertions come first (a Mojo prove(by=nonlinear) has no body)
    prove(0 <= x * z, by=nonlinear, requires=(x <= 0xFFFF, z <= 0xFFFF))
    prove(x * z <= 0xFFFF * 0xFFFF, by=nonlinear, requires=(x <= 0xFFFF, z <= 0xFFFF))
    prove(x * z == UInt32(x * z), by=nonlinear, requires=(x <= 0xFFFF, z <= 0xFFFF, x * z <= 0xFFFF * 0xFFFF))


def test_quantifier():
    prove(forall(int, lambda x, y: implies(0 <= x and x < 100 and 0 <= y and y < 100, my_spec_fun(x, y) >= x)))
    prove(my_spec_fun(10, 20) == 30)
    prove(exists(int, lambda x, y: my_spec_fun(x, y) == 30))


def test_single_trigger1():
    assume(forall(int, lambda x, y: implies(f1(x) < 100 and f1(y) < 100, trigger(my_spec_fun(x, y)) >= x)))


def test_single_trigger2():
    assume(forall(int, lambda x, y: implies(trigger(f1(x)) < 100 and trigger(f1(y)) < 100, my_spec_fun(x, y) >= x)))


def test_auto_trigger1():
    assume(forall(int, lambda x, y: implies(f1(x) < 100 and f1(y) < 100, my_spec_fun(x, y) >= x)))


def test_auto_trigger2():
    assume(forall(int, lambda x, y: implies(f1(x) < 100 and f1(y) < 100, my_spec_fun(3, y) >= 3)))


@spec
def simple_conjuncts(x: int, y: int) -> Bool:
    return 1 < x and implies(y > 9, x + y < 50) and x < 100 and y < 100


@spec
def complex_conjuncts(x: int, y: int) -> Bool:
    var b = x < y
    return b and (implies(b, b) and implies(not b, not b) if False else implies(b, b) or not b) and implies(False, True)


@proof
def binary_ops[A: AnyType](a: A, x: int):
    prove(implies(False, True))
    prove(implies(True and False, False and False))
    prove(not (True and implies(False, False) and False))
    prove(implies(False, implies(False, False)))
    prove(implies(False, implies(False, False)))
    prove(not implies(implies(False, False), False))
    prove(implies(False, implies(False, False)))
    prove(not implies(implies(False, False), False))
    prove(implies(False, implies(False, False)))
    prove(2 + 2 != 3)
    prove(a == a)
    prove(iff(False, True and False))


@proof
@requires(0 <= i + 1 and i + 1 <= j + 10 and j + 10 < k + 7)
@ensures(j < k)
def chained_comparisons(i: int, j: int, k: int):
    pass


def test_views():
    var v: List[UInt8] = []
    v.append(10)
    v.append(20)
    prove(v[0] == 10)
    prove(v[1] == 20)


@requires(x < 100 and y < 100)
def test_ghost(x: UInt32, y: UInt32):
    var u = ghost(my_spec_fun(x, y))
    var v = ghost(u + 1)
    prove(v == x + y + 1)
    v = ghost(v + 1)
    var w = ghost(v + 2)
    prove(w == x + y + 4)


trait T:
    @requires(0 <= i and i < 10 and 0 <= j and j < 10)
    @ensures(i <= result and j <= result)
    def my_function_with_a_default(self, i: UInt32, j: UInt32) -> UInt32:
        if i >= j:
            return i
        return j


@fieldwise_init
struct S1(T):
    pass


@fieldwise_init
struct S2(T):
    @ensures(result == i + j)
    def my_function_with_a_default(self, i: UInt32, j: UInt32) -> UInt32:
        return i + j


def main():
    pass
