# verus-test: examples/exec_termination_example.rs
# verus-expect: ok
# In exec_basic_loop_break, `invariant_except_break i <= 9` / `invariant 0 <= i <= 10` /
# `ensures 1 <= i` become Mojo loop invariants (not required at `break`) and `loop_ensures`.
@ensures(result == i)
@decreases(i)
def exec_basic_recursive_expr(i: UInt64) -> UInt64:
    if i == 0:
        return 0
    return 1 + exec_basic_recursive_expr(i - 1)


@decreases(i)
def exec_basic_recursive_stmt(i: UInt64):
    if i != 0:
        exec_basic_recursive_stmt(i - 1)


def exec_basic_while_loop():
    var i = 0
    while i < 10:
        invariant(i <= 10)
        decreases(10 - i)
        i = i + 1
    prove(i == 10)


def exec_nested_while_loop():
    var i = 0
    var j = 0
    while i < 10:
        invariant(i <= 10)
        invariant(j <= 5)
        decreases(10 - i)
        i = i + 1
        while j < 5:
            invariant(j <= 5)
            decreases(5 - j)
            j = j + 1


def exec_basic_loop_break():
    var i: Int8 = 0
    while True:
        invariant(0 <= i and i <= 9)
        loop_ensures(1 <= i)
        decreases(10 - i)
        i = i + 1
        if i == 10:
            break


def exec_for_loop():
    var n: UInt64 = 0
    for x in range(10):
        invariant(n == x * 3)
        n += 3


def exec_for_loop_2():
    var n: UInt64 = 0
    var end = 10
    for x in range(end):
        invariant(n == x * 3)
        invariant(end == 10)
        n += 3


@requires(i <= 10)
@decreases(i)
def exec_basic_recursive_stmt_basic_while_loop(var i: UInt64):
    var initial_i = ghost(i)
    while i > 0 and i <= 10:
        invariant(0 <= i and i <= 10)
        invariant(i <= initial_i)
        decreases(i)
        exec_basic_recursive_stmt_basic_while_loop(i - 1)
        i -= 1
