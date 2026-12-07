# verus-test: recursion.rs::mutual_stmt_decrease_fail2
# verus-expect: fail 2
@proof
@decreases(2 * x)
def f(x: nat):
    use_lemma(g(x + 1, x + 2))  # FAILS


@proof
@decreases(y * z)
def g(y: nat, z: nat):
    use_lemma(f(y + z))  # FAILS
