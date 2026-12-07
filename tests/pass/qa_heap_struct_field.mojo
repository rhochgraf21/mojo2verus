# Untracked memory held in a struct field (as the manual's ParameterizedArray does), verified: method contracts
# state the heap facts about `self._data`, and callers prove them.
from std.memory import alloc, dealloc, Layout, ThinAllocation


struct Counter(Movable):
    var _data: Pointer[Int, MutUntrackedOrigin]

    @ensures(live(self._data) and start(self._data) and cells(self._data) == 1 and init(self._data) and self._data[] == 0)
    def __init__(out self):
        self._data = alloc(Layout[Int].single()).unsafe_leak()
        self._data.unsafe_write(0)

    @requires(live(self._data) and start(self._data) and cells(self._data) == 1 and init(self._data))
    @requires(self._data[] < 1000)
    @ensures(self._data == old(self)._data)
    @ensures(live(self._data) and start(self._data) and cells(self._data) == 1 and init(self._data))
    @ensures(self._data[] == old(self._data[]) + 1)
    @modifies(self._data)
    def bump(mut self):
        self._data[] = self._data[] + 1

    @requires(live(self._data) and init(self._data))
    @ensures(result == self._data[])
    def get(self) -> Int:
        return self._data[]


def main():
    var c = Counter()
    c.bump()
    c.bump()
    var v = c.get()
    prove(v == 2)
    print(v)
    dealloc(ThinAllocation(unsafe_owned_ptr=c._data).unsafe_with_layout(Layout[Int].single()))
