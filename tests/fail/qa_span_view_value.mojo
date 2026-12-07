# expect-stage: translate
# expect-error: the Span `to_span` returns
# The Span a view function returns is only modeled where a Span is expected; storing it as a value is rejected.


def to_span(ref list: List[Int]) -> Span[Int, origin_of(list)]:
    return Span(list)


def main():
    var xs: List[Int] = [1, 2]
    print(to_span(xs)[0])
