# Facts about variables assigned inside `try` survive (ghost snapshots on the run-once loop).
@requires(x < 100)
@ensures(result == x + 1)
def may_fail(x: Int) raises -> Int:
    if x < 0:
        raise "neg"
    return x + 1


@requires(0 <= start and start < 50)
@ensures(result >= start)
def bump(start: Int) -> Int:
    var acc = start
    try:
        acc = may_fail(acc)
        acc += 1
    except e:
        acc = start
    prove(acc >= start)
    return acc
