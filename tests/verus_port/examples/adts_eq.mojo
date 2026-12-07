# verus-test: examples/adts_eq.rs
# verus-expect: ok
@fieldwise_init
struct Thing(Copyable):
    pass


@fieldwise_init
struct Car(Copyable):
    var thing: Thing
    var four_doors: Bool


def one():
    var c1 = Car(Thing(), True)
    var c2 = Car(Thing(), True)
    prove(c1 == c2)
    var t1 = Thing()
    var t2 = Thing()
    prove(t1 == t2)


def main():
    pass
