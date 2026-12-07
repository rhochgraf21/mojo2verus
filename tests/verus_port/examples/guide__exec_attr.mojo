# verus-test: examples/guide/exec_attr.rs
# verus-expect: ok
# This example shows Verus's attribute syntax (#[verus_spec], proof!, proof_decl!); the port uses
# the ordinary Mojo spec DSL. Partial port: exec_tracked / exec_tracked_test / exec_external_test
# (Tracked/Ghost `with` parameters) are omitted. `v@ =~= Seq::new(i, |k| k as u32)` is stated
# elementwise; `returns f(x, y)` is an ensures about the function's own spec twin.
@requires(x < 100 and y < 100)
@ensures(result < 200)
def my_exec_fun(x: UInt32, y: UInt32) -> UInt32:
    return x + y


@ensures(True)
def test_for_loop(n: UInt32) -> List[UInt32]:
    var v: List[UInt32] = []
    for i in range(n):
        invariant(len(v) == i and forall(int, lambda k: implies(0 <= k and k < i, v[k] == k)))
        v.append(i)
    return v^


def exec_with_proof():
    var i = ghost(0)
    prove(True)
    _ = test_for_loop(10)
    prove(i == 0)


@requires(x < 100 and y < 100)
@ensures(result == f(x, y))
def f(x: UInt32, y: UInt32) -> UInt32:
    prove(True)
    prove(True)
    return x + y


@requires(x < 100)
@ensures(result == f2(x))
def f2(x: UInt32) -> UInt32:
    return f(x, 1)
