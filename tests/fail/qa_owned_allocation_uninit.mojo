# expect-stage: verus
# expect-mojo: 15
# An owned Allocation field starts uninitialized: reading a cell before anything was stored there is undefined in
# Mojo, so it is a proof obligation that fails here.
from std.memory import Allocation, Layout, alloc, dealloc


struct Buf(Movable):
    var cells: Allocation[Int64]

    def __init__(out self):
        self.cells = alloc(Layout[Int64](count=4))

    def first(self) -> Int64:
        return self.cells.unsafe_span()[0]

    def __deinit__(deinit self):
        dealloc(self.cells^)


def main():
    var b = Buf()
    print(b.first())
