# expect-error: assertion failed
# Found by tests/qa/realworld.py (the stdlib's os/test_trap.mojo): a reachable abort() must fail verification, and
# the compiled translation stops like Mojo (it printed nothing and exited 0 before mojo_abort).
from std.os import abort


def main():
    abort("hello world")
