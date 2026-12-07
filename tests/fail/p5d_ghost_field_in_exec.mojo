# expect-error: ghost state
# A struct's ghost state cannot reach executable values.
from m2v import PPtr, PtrPointsTo, TrackedMap


@ghost
struct State(Movable):
    var count: Int

    def __init__(out self):
        self.count = 0


struct Holder(Movable):
    var gs: State

    def __init__(out self):
        self.gs = State()


def main():
    var h = Holder()
    print(h.gs.count)
