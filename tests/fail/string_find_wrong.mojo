# expect-error: postcondition not satisfied
# find("") is 0 regardless of start (docs/semantics-facts.md), not `start`.
@requires(start >= 0 and start <= 100)
@ensures(result == start)
def empty_find(s: String, start: Int) -> Int:
    return s.find("", start)
