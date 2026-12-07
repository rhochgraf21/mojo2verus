# expect-stage: verus
# expect-mojo: 9
# A dangling pointer points at no allocation: dereferencing it can never be proved.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var p = Pointer[Int, MutUntrackedOrigin].unsafe_dangling()
    print(p[])
