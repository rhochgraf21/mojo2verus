# verus-test: regression.rs::arithmetic_trigger_choose_issue923
# verus-expect: ok
@proof
def foo(a: nat, b: nat):
    var i = choose(nat, lambda i: a == trigger(b * i))
