# verus-test: recursion.rs::multidecrease1_fail3
# verus-expect: fail 1
# `decreases j, k` (lexicographic) is `@decreases(j, k)`.
@proof
@decreases(i)
def dec1(i: nat):
    if 0 < i:
        use_lemma(dec1(i - 1))
        use_lemma(dec2(i, 100 * i))


@proof
@decreases(j, k)
def dec2(j: nat, k: nat):
    if 0 < k:
        use_lemma(dec2(j, k - 1))
    if 0 < j:
        use_lemma(dec2(j - 1, 100 * j + k))
        use_lemma(dec1(j))  # FAILS
