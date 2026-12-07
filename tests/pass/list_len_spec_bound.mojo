# A List variable's length is an Int in specifications too, on request: `use_lemma(lemma_list_len_fits(xs))` (the
# modeling fact `len()` gives exec code).
@spec
def size(a: List[Int]) -> Int:
    return len(a)


@ensures(size(a) <= Int.MAX)
def bounded(a: List[Int]):
    use_lemma(lemma_list_len_fits(a))


@ensures(size(old(a)) <= Int.MAX and len(a) == len(old(a)) + 1)
def grow(mut a: List[Int]):
    use_lemma(lemma_list_len_fits(a))
    a.append(0)


def local_list() -> Int:
    var b = List[Int]()
    b.append(1)
    use_lemma(lemma_list_len_fits(b))
    prove(size(b) <= Int.MAX)
    return 0
