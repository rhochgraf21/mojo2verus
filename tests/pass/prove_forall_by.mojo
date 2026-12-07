# `prove(forall(T, lambda x: P), by=lemma(..x..))`: Verus's `assert forall|x| P by { lemma(..x..); }`.
@spec
@decreases(n)
def cnt(a: List[Int], n: Int, v: Int) -> Int:
    if n <= 0 or n > len(a):
        return 0
    return cnt(a, n - 1, v) + (1 if a[n - 1] == v else 0)


@proof
@requires(0 <= n and n <= len(a) and n <= len(b) and 0 <= s)
@requires(forall(Int, lambda i: implies(0 <= i and i < n and i != s, trigger(b[i]) == a[i])))
@ensures(cnt(b, n, v) == cnt(a, n, v) - (1 if s < n and a[s] == v else 0) + (1 if s < n and b[s] == v else 0))
@decreases(n)
def lemma_cnt_set1(a: List[Int], b: List[Int], s: Int, n: Int, v: Int):
    if n > 0:
        use_lemma(lemma_cnt_set1(a, b, s, n - 1, v))


@proof
@requires(0 <= n and n <= len(a) and n <= len(b) and 0 <= s)
@requires(forall(Int, lambda i: implies(0 <= i and i < n and i != s, trigger(b[i]) == a[i])))
@ensures(forall(Int, lambda v: trigger(cnt(b, n, v)) == cnt(a, n, v) - (1 if s < n and a[s] == v else 0) + (1 if s < n and b[s] == v else 0)))
def lemma_cnt_set(a: List[Int], b: List[Int], s: Int, n: Int):
    prove(forall(Int, lambda v: cnt(b, n, v) == cnt(a, n, v) - (1 if s < n and a[s] == v else 0) + (1 if s < n and b[s] == v else 0)),
          by=lemma_cnt_set1(a, b, s, n, v))


def main():
    print(1)
