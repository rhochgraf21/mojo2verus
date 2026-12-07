# verus-test: recursion.rs::mutual_stmt_decrease2
# verus-expect: ok
# Verus nat `(y + z) / 2` is floor division `(y + z) // 2`.
@proof
@decreases(2 * x)
def f(x: nat):
    if x > 0:
        use_lemma(g(x - 1, x - 1))


@proof
@decreases(y + z)
def g(y: nat, z: nat):
    if y > 0 and z > 0:
        use_lemma(f((y + z) // 2 - 1))
