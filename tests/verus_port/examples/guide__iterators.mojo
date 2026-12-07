# verus-test: examples/guide/iterators.rs
# verus-expect: ok
# Partial port. The user-defined iterators (VecIterator with prophetic IteratorSpec, IterCtr,
# the 42/43 double-ended iterator) rely on references stored in structs and prophecy, and are
# omitted, along with test_next, test_reversed (`.rev()`, Seq reverse) and infinite_ctr. The
# client loops test_basic / all_positive (over `vec_iter(v)`) iterate the List directly;
# `iter.index()` is loop_index() and `iter.seq()[i]` is the list element.
def test_basic():
    var v: List[UInt8] = [1, 2, 3, 4, 5, 6]
    var w: List[UInt8] = []
    for x in v:
        invariant(len(w) == loop_index())
        invariant(forall(int, lambda i: implies(0 <= i and i < len(w), w[i] == v[i])))
        w.append(x)
    prove(len(w) == len(v))
    prove(forall(int, lambda i: implies(0 <= i and i < len(v), w[i] == v[i])))


@ensures(iff(result, forall(int, lambda i: implies(0 <= i and i < len(v), v[i] > 0))))
def all_positive(v: List[UInt8]) -> Bool:
    var b: Bool = True
    for x in v:
        invariant(iff(b, forall(int, lambda i: implies(0 <= i and i < loop_index(), v[i] > 0))))
        b = b and x > 0
    return b


@ensures(len(result) == n)
@ensures(forall(int, lambda i: implies(0 <= i and i < n, result[i] == i)))
def build_range(n: UInt32) -> List[UInt32]:
    var v: List[UInt32] = []
    for i in range(n):
        invariant(len(v) == i)
        invariant(forall(int, lambda j: implies(0 <= j and j < len(v), v[j] == j)))
        v.append(i)
    return v^


def sum_multiples_of_3() -> UInt64:
    var n: UInt64 = 0
    for x in range(10):
        invariant(n == x * 3)
        n += 3
    prove(n == 30)
    return n
