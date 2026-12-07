# expect-error: pass it to a Span argument or bind it with `var`
# A function returning `Span(arg)` is a view of its argument (batch 4, `qa_span_view_fn`); a call is a span only
# where the translator can track its base: as a Span argument or bound with `var`. Other uses are rejected.
def first_two(xs: List[Int]) -> Span[Int, origin_of(xs)]:
    return Span(xs)


def main():
    var xs: List[Int] = [1, 2, 3]
    print(len(first_two(xs)))
