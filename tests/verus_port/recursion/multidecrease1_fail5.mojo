# verus-test: recursion.rs::multidecrease1_fail5
# verus-expect: reject
@proof
@decreases(i)
def dec1(i: nat):
    if 0 < i:
        use_lemma(dec1(i - 1))
        use_lemma(dec2(i, 100 * i))  # FAILS


@proof
def dec2(j: nat, k: nat):
    if 0 < j:
        use_lemma(dec1(j - 1))
