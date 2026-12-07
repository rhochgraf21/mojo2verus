# expect-stage: verus
# expect-mojo: 12
# An opaque `mut self` method (here `List.reverse`, which has no model) may leave the receiver with any value:
# a proof that the list is unchanged must fail (Mojo reverses it).
def main():
    var xs: List[Int] = [3, 1, 2]
    xs.reverse()
    # the List may be any value now: even its length is unknown
    if len(xs) > 0:
        var first = xs[0]
        # this would hold if the call were assumed to change nothing
        assert first == 3
