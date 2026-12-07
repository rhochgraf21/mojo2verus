# expect-unverified
# check-flags: --wrapping
# The lifecycle pages' patterns (batch 4): an origin-erased pointer to a local (`recorder`, run-time only, so
# this does not verify), destructors recording into it, the documented `a + (b - c) * d` order, `_ = x` as a last
# use, named `deinit` methods of `not Deinitable` types, `T.__deinit__(value^)`, and an Allocation field printed
# through `unsafe_span()`.
from std.memory import Allocation, Layout, alloc, dealloc

comptime Recorder = Pointer[List[String], MutUntrackedOrigin]


def recorder(mut events: List[String]) -> Recorder:
    return Pointer(to=events).unsafe_origin_cast[MutUntrackedOrigin]()


def record(into: Recorder, var event: String):
    into[].append(event^)


@fieldwise_init
struct Number(Copyable, Writable):
    var value: Int
    var events: Recorder

    def __deinit__(deinit self):
        record(self.events, String("Destroying Number(value=", self.value, ")"))

    def __add__(self, other: Self) -> Self:
        return Number(self.value + other.value, self.events)

    def __sub__(self, other: Self) -> Self:
        return Number(self.value - other.value, self.events)

    def __mul__(self, other: Self) -> Self:
        return Number(self.value * other.value, self.events)

    def write_to(self, mut writer: Some[Writer]):
        writer.write("Number(value=", self.value, ")")


@fieldwise_init
struct Basic(Movable):
    var name: String
    var events: Recorder

    def __deinit__(deinit self):
        record(self.events, String("Destroying Basic: ", self.name))


struct Tally(not Deinitable, Movable):
    var counts: Allocation[Int64]
    var events: Recorder

    def __init__(out self, buckets: Int, events: Recorder):
        self.counts = alloc(Layout[Int64](count=buckets))
        self.counts.unsafe_span().fill(0)
        self.events = events

    def bump(mut self, bucket: Int):
        self.counts.unsafe_span()[bucket] += 1

    def destroy(deinit self):
        record(self.events, String("Destroying Tally: ", self.counts.unsafe_span()))
        dealloc(self.counts^)


def consume[T: Movable, //, Cleanup: def(var T)](var value: T, f: Cleanup):
    f(value^)


def main():
    var events = List[String]()
    var log = recorder(events)
    var a = Number(1, log)
    var b = Number(2, log)
    var c = Number(3, log)
    var d = Number(4, log)
    var rendered = String(a + (b - c) * d)
    print(rendered)
    var g = Basic("held", log)
    record(log, "work")
    _ = g
    var t = Tally(3, log)
    t.bump(2)
    t^.destroy()
    comptime drop_it = lambda [T: Deinitable](var value: T): T.__deinit__(value^)
    consume(Basic("generic", log), drop_it[Basic])
    for i in range(len(events)):
        print(events[i])
