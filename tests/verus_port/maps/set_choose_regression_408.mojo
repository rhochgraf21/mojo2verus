# verus-test: maps.rs::set_choose_regression_408
# verus-expect: ok
# `Set<nat>` is `Set[nat]` (a vstd Set in specs; Mojo sets are always finite); `m.choose()` is
# vstd's `choose|a| m.contains(a)`, i.e. `choose(nat, lambda a: a in m)`.
@proof
@requires(len(m) > 0)
def choose_contains_set(m: Set[nat]):
    var c = choose(nat, lambda a: a in m)
    prove(c in m)
