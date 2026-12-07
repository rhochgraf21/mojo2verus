# verus-test: recursion.rs::stmt_decrease_fail
# verus-expect: fail 1
@proof
@decreases(i)
def count_down_stmt(i: nat):
    if i != 0:
        use_lemma(count_down_stmt(i + 1))  # FAILS
