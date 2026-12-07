# verus-test: std.rs::panic_ok
# verus-expect: ok
# `panic!` is Mojo's `abort`; `assert!` is Mojo's `assert`.
from std.os import abort


def test():
    if 2 + 2 == 3:
        abort("2 + 2 = 3")
    assert 2 + 2 == 4
