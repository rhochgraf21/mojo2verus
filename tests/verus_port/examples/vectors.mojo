# verus-test: examples/vectors.rs
# verus-expect: ok
# Partial port: pop_test/push_test need an uninterpreted spec function (no Mojo counterpart) and are
# omitted, as is the unverified Rust main. `v@ =~= Seq::new(5, |i| i)` is stated elementwise.
# mojo2verus always uses loop_isolation(false), so the *_no_spinoff variants differ only by name.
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


@ensures(len(v) == len(old(v)))
@ensures(forall(int, lambda i: implies(0 <= i and i < len(old(v)), v[i] == old(v)[len(old(v)) - i - 1])))
def reverse(mut v: List[UInt64]):
    var length = UInt(len(v))
    var v1 = ghost(v)
    for n in range(length // 2):
        invariant(length == len(v))
        invariant(forall(int, lambda i: implies(0 <= i and i < n, v[i] == v1[length - i - 1])))
        invariant(forall(int, lambda i: implies(0 <= i and i < n, v1[i] == v[length - i - 1])))
        invariant(forall(int, lambda i: implies(n <= i and i + n < length, trigger(v[i]) == v1[i])))
        var x = v[n]
        var y = v[length - 1 - n]
        v[n] = y
        v[length - 1 - n] = x


@requires(forall(int, lambda i, j: implies(0 <= i and i <= j and j < len(v), v[i] <= v[j])))
@requires(exists(int, lambda i: 0 <= i and i < len(v) and k == v[i]))
@ensures(result < len(v))
@ensures(k == v[result])
def binary_search_no_spinoff(v: List[UInt64], k: UInt64) -> UInt:
    var i1: UInt = 0
    var i2: UInt = UInt(len(v)) - 1
    while i1 != i2:
        invariant(i2 < len(v))
        invariant(exists(int, lambda i: i1 <= i and i <= i2 and k == v[i]))
        decreases(i2 - i1)
        var d = ghost(i2 - i1)
        var ix = i1 + (i2 - i1) // 2
        if v[ix] < k:
            i1 = ix + 1
        else:
            i2 = ix
        prove(i2 - i1 < d)
    return i1


@ensures(len(v) == len(old(v)))
@ensures(forall(int, lambda i: implies(0 <= i and i < len(old(v)), v[i] == old(v)[len(old(v)) - i - 1])))
def reverse_no_spinoff(mut v: List[UInt64]):
    var length = UInt(len(v))
    var v1 = ghost(v)
    for n in range(length // 2):
        invariant(length == len(v))
        invariant(forall(int, lambda i: implies(0 <= i and i < n, v[i] == v1[length - i - 1])))
        invariant(forall(int, lambda i: implies(0 <= i and i < n, v1[i] == v[length - i - 1])))
        invariant(forall(int, lambda i: implies(n <= i and i + n < length, trigger(v[i]) == v1[i])))
        var x = v[n]
        var y = v[length - 1 - n]
        v[n] = y
        v[length - 1 - n] = x


def pusher() -> List[UInt64]:
    var v: List[UInt64] = []
    v.append(0)
    v.append(1)
    v.append(2)
    v.append(3)
    v.append(4)
    prove(len(v) == 5 and forall(int, lambda i: implies(0 <= i and i < 5, v[i] == i)))
    prove(v[2] == 2)
    _ = v.pop()
    v.append(4)
    prove(len(v) == 5 and forall(int, lambda i: implies(0 <= i and i < 5, v[i] == i)))
    return v^
