# The recorder pattern, verified: a local List whose address escapes with its origin erased lives in the ghost
# heap; appends through the pointer are seen by later reads of the name.
comptime Recorder = Pointer[List[String], MutUntrackedOrigin]


def recorder(mut events: List[String]) -> Recorder:
    return Pointer(to=events).unsafe_origin_cast[MutUntrackedOrigin]()


@requires(init(into) and len(into[]) < 1000)
@ensures(init(into) and len(into[]) == len(old(into[])) + 1)
@modifies(into)
def record(into: Recorder, var event: String):
    into[].append(event^)


def main():
    var events = List[String]()
    var log = recorder(events)
    record(log, "first")
    record(log, "second")
    prove(len(events) == 2)
    print(len(events), events[0], events[1])
