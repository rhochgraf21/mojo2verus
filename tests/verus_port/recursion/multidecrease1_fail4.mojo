# verus-test: recursion.rs::multidecrease1_fail4
# verus-expect: reject
# `decreases j, k` (lexicographic) is `@decreases(j, k)`.
@proof
def dec1(i: nat):
    if 0 < i:
        use_lemma(dec2(i, 100 * i))  # FAILS


@proof
@decreases(j, k)
def dec2(j: nat, k: nat):
    if 0 < k:
        use_lemma(dec2(j, k - 1))
    if 0 < j:
        use_lemma(dec2(j - 1, 100 * j + k))
        use_lemma(dec1(j - 1))
