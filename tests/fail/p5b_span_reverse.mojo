# expect-error: Span.reverse() is rejected
# Mojo 1.2's Span.reverse() misorders lengths 2, 5, 6, 9, ... (tests/facts/p5b_span_reverse.mojo): no faithful spec.
def main():
    var xs: List[Int] = [1, 2, 3, 4, 5]
    var s = Span(xs)
    s.reverse()
    print(xs[0])
