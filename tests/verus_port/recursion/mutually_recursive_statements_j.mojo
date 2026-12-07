# verus-test: recursion.rs::mutually_recursive_statements_j
# verus-expect: ok
@proof
@decreases(i)
def count_down_a_stmt(i: nat):
    if i != 0:
        use_lemma(count_down_b_stmt(i - 1))


@proof
@decreases(j)
def count_down_b_stmt(j: nat):
    if j != 0:
        use_lemma(count_down_a_stmt(j - 1))
