# expect-stage: translate
# expect-error: only values (no pointers
# An opaque stdlib function receiving a pointer could read or write anything reachable through it, which the
# verified permission model cannot express: rejected.
from std.memory.alloc import alloc, dealloc, Layout
from std.memory import forget_deinit


def main():
    var a = alloc(Layout[Int32](count=8))
    forget_deinit(a^)
