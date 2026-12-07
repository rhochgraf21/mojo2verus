# verus-test: std.rs::panic_fails
# verus-expect: fail 3
from std.os import abort


def test1():
    abort()  # FAILS


def test2():
    abort("4 = 3")  # FAILS


def test3():
    assert 2 + 2 == 3  # FAILS
