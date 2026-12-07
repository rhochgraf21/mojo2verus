# verus-test: loops.rs::loop_continue_no_break
# verus-expect: fail 4
@partial
def test():
    var i = 0
    while i < 5:
        invariant(i <= 5)
        continue
    prove(i == 5)


@partial
def test_fail_beginning():
    var x = 0
    var i = 7
    while i < 5:
        invariant(x == 1)  # FAILS
        x = 1
        continue


@partial
def test_fail_at_continue():
    var x = 2
    var i = 7
    while i < 5:
        invariant(x == 2)
        x = 1
        continue  # FAILS


@partial
def test_fail_at_end_after_continue(b: Bool):
    var x = 2
    var i = 7
    while i < 5:
        invariant(x == 2)  # FAILS
        if b:
            continue
        x = 1


@partial
def test_fail_at_end_after_continue_except_break(b: Bool):
    var x = 2
    var i = 7
    while True:
        invariant(x == 2)  # FAILS
        if b:
            continue
        x = 1
