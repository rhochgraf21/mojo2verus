# verus-test: recursion.rs::mutual_stmt_decrease_fail
# verus-expect: fail 2
@proof
@decreases(i)
def count_down_a_stmt(i: nat):
    if i != 0:
        use_lemma(count_down_b_stmt(i + 1))  # FAILS


@proof
@decreases(i)
def count_down_b_stmt(i: nat):
    if i != 0:
        use_lemma(count_down_a_stmt(i + 1))  # FAILS
