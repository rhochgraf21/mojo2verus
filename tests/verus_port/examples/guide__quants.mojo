# verus-test: examples/guide/quants.rs
# verus-expect: ok
# (expect-warnings in Verus: the file verifies; the warnings are trigger notes.)
# Partial port. Omitted: test_seq_recursive (Seq drop_last/last and reveal_with_fuel),
# seq_update_different (Seq update), test_multitriggers (its assertion needs the second of two
# alternative trigger groups; trigger() can only express one group), everything using an
# uninterpreted spec function or choose (test_choose_*, module M, lemma_even_f, test_even_f,
# lemma_g_proves_f, test_g_proves_f). In test_distinct3/test_distinct4 the `#![trigger s[i], s[j]]`
# group is written with trigger(); test_distinct4's second group is dropped.
@spec
def is_even(i: int) -> Bool:
    return i % 2 == 0


@proof
@requires(len(s) == 5)
@requires(is_even(s[0]) and is_even(s[1]) and is_even(s[3]) and is_even(s[3]) and is_even(s[4]))
def test_seq_5_is_evens(s: List[int]):
    prove(is_even(s[3]))


@spec
def is_odd(i: int) -> Bool:
    return i % 2 == 1


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i: implies(0 <= i and i < len(s), trigger(is_even(s[i])))))
def test_use_forall(s: List[int]):
    prove(is_even(s[3]))


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i: implies(0 <= i and i < len(s), trigger(is_even(s[i])))))
def test_use_forall_succeeds1(s: List[int]):
    prove(is_even(s[3]))
    prove(s[3] % 2 == 0)


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i: implies(0 <= i and i < len(s), is_even(trigger(s[i])))))
def test_use_forall_succeeds2(s: List[int]):
    prove(s[3] % 2 == 0)


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i: implies(0 <= i and i < len(s), is_even(s[i]))))
def test_use_forall_succeeds4(s: List[int]):
    prove(s[3] % 2 == 0)


@spec
def is_distinct(x: int, y: int) -> Bool:
    return x != y


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i, j: implies(0 <= i and i < j and j < len(s), trigger(is_distinct(s[i], s[j])))))
def test_distinct1(s: List[int]):
    prove(is_distinct(s[2], s[4]))


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i, j: implies(0 <= i and i < j and j < len(s), trigger(s[i]) != trigger(s[j]))))
def test_distinct2(s: List[int]):
    prove(s[4] != s[2])


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i, j: implies(0 <= i and i < j and j < len(s), trigger(s[i]) != trigger(s[j]))))
def test_distinct3(s: List[int]):
    prove(s[4] != s[2])


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i, j: implies(0 <= i and i < j and j < len(s), trigger(s[i]) != trigger(s[j]))))
def test_distinct4(s: List[int]):
    prove(s[4] != s[2])


@proof
@requires(5 <= len(s))
@requires(forall(int, lambda i, j: implies(0 <= i and i <= j and j < len(s), s[i] <= s[j])))
def test_sorted_good(s: List[int]):
    prove(s[2] <= s[4])


@proof
def test_exists_succeeds():
    prove(is_even(4))
    prove(not is_even(5))
    prove(is_even(6))
    prove(exists(int, lambda i: trigger(is_even(i))))


@proof
@ensures(implies(is_distinct(i, j), is_distinct(j, i)))
def hoisted_forall(i: int, j: int):
    pass


@proof
@requires(x == i + 1 and is_distinct(i, 5))
def hoisted_exists(x: int, i: int):
    prove(x != 6)


@requires(forall(int, lambda i, j: implies(0 <= i and i <= j and j < len(v), v[i] <= v[j])))
@requires(exists(int, lambda i: 0 <= i and i < len(v) and k == v[i]))
@ensures(result < len(v))
@ensures(k == v[result])
def binary_search(v: List[UInt64], k: UInt64) -> UInt:
    var i1: UInt = 0
    var i2: UInt = UInt(len(v)) - 1
    while i1 != i2:
        invariant(i2 < len(v))
        invariant(exists(int, lambda i: i1 <= i and i <= i2 and k == v[i]))
        invariant(forall(int, lambda i, j: implies(0 <= i and i <= j and j < len(v), v[i] <= v[j])))
        decreases(i2 - i1)
        var ix = i1 + (i2 - i1) // 2
        if v[ix] < k:
            i1 = ix + 1
        else:
            i2 = ix
    return i1


def main():
    var v: List[UInt64] = []
    v.append(0)
    v.append(10)
    v.append(20)
    v.append(30)
    v.append(40)
    prove(v[3] == 30)
    var r = binary_search(v, 30)
    prove(r == 3)
