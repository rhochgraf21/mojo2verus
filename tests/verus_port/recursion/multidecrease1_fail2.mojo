# verus-test: recursion.rs::multidecrease1_fail2
# verus-expect: fail 2
# `decreases j, k` (lexicographic) is `@decreases(j, k)`.
@proof
@decreases(i)
def dec1(i: nat):
    if 0 < i:
        use_lemma(dec1(i - 1))
        use_lemma(dec2(i + 1, 100 * i))  # FAILS


@proof
@decreases(j, k)
def dec2(j: nat, k: nat):
    if 0 < k:
        use_lemma(dec2(j, k - 1))
    if 0 < j:
        use_lemma(dec2(j, 100 * j + k))  # FAILS
        use_lemma(dec1(j - 1))
