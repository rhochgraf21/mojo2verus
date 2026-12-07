# verus-test: summer_school.rs::e21_pass
# verus-expect: ok
# `usize` indices are `UInt`; exec indexing converts with `Int(i)` (the translator requires Int indices).
@spec
def is_sorted(intseq: List[Int]) -> Bool:
    return forall(Int, lambda i, j: implies(0 <= i and i < j and j < len(intseq), intseq[i] <= intseq[j]))


@spec
def view_u64(u64seq: List[UInt64]) -> List[Int]:
    return map(u64seq, lambda u: Int(u))


@partial
@requires(is_sorted(view_u64(haystack)))
@ensures(result <= len(haystack))
@ensures(forall(Int, lambda i: implies(0 <= i and i < result, haystack[i] < needle)))
@ensures(forall(Int, lambda i: implies(result <= i and i < len(haystack), needle <= haystack[i])))
def binary_search(haystack: List[UInt64], needle: UInt64) -> UInt:
    var low: UInt = 0
    var high: UInt = UInt(len(haystack))
    while low < high:
        invariant(is_sorted(view_u64(haystack)))
        invariant(low <= high)
        invariant(high <= len(haystack))
        invariant(forall(Int, lambda i: implies(0 <= i and i < low, haystack[i] < needle)))
        invariant(forall(Int, lambda i: implies(high <= i and i < len(haystack), needle <= haystack[i])))
        var decr = ghost(high - low)
        var mid = low + (high - low) // 2
        if haystack[Int(mid)] < needle:
            var old_low = ghost(low)
            low = mid + 1
            prove(forall(Int, lambda i: implies(0 <= i and i < low, haystack[i] < needle)), by=lemma_le_mid(haystack, mid))
        else:
            var old_high = ghost(high)
            high = mid
            prove(forall(Int, lambda i: implies(high < i and i < len(haystack), needle <= haystack[i])), by=lemma_mid_le(haystack, mid))
        prove(high - low < decr)
    return low


# The two `assert forall ... by { assert(view_u64(..)[i] <= view_u64(..)[mid]); }` bodies use the
# bound variable `i`; the DSL's `by=` takes a lemma, so each body becomes a lemma over all `i`.
@proof
@requires(is_sorted(view_u64(h)) and 0 <= mid and mid < len(h))
@ensures(forall(Int, lambda i: implies(0 <= i and i <= mid, view_u64(h)[i] <= view_u64(h)[mid])))
def lemma_le_mid(h: List[UInt64], mid: int):
    pass


@proof
@requires(is_sorted(view_u64(h)) and 0 <= mid and mid < len(h))
@ensures(forall(Int, lambda i: implies(mid <= i and i < len(h), view_u64(h)[mid] <= view_u64(h)[i])))
def lemma_mid_le(h: List[UInt64], mid: int):
    pass
