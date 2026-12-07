# verus-test: recursion.rs::basic_correctness_stmt
# verus-expect: ok
@proof
@decreases(i)
def count_down_stmt(i: nat):
    if i != 0:
        use_lemma(count_down_stmt(i - 1))
