# verus-test: regression.rs::field_update_regression_1591
# verus-expect: ok
# `Map::<usize, bool>::empty().insert(pcb.pid, false)` is the ghost dict literal `{pcb.pid: False}`.
@fieldwise_init
struct PCB(Copyable):
    var pid: UInt
    var parent_pid: UInt


def test(mut pcb: PCB):
    pcb.parent_pid = 10
    var m = ghost(Dict[UInt, Bool]())
    var m2 = ghost({pcb.pid: False})
    prove(pcb.pid in m2)
