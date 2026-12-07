# verus-test: recursion.rs::multidecrease1_fail1
# verus-expect: fail 2
# `decreases j, k` (lexicographic) is `@decreases(j, k)`.
@proof
@decreases(i)
def dec1(i: nat):
    if 0 < i:
        use_lemma(dec1(i))  # FAILS
        use_lemma(dec2(i, 100 * i))


@proof
@decreases(j, k)
def dec2(j: nat, k: nat):
    if 0 < k:
        use_lemma(dec2(j, k))  # FAILS
    if 0 < j:
        use_lemma(dec2(j - 1, 100 * j + k))
        use_lemma(dec1(j - 1))
