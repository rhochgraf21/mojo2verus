# expect-stage: verus
# atol raises on some inputs: a function promising never to raise cannot call it on an unconstrained string.


@ensures_err(False)
def parse(s: String) raises -> Int:
    return atol(s)


def main() raises:
    print(parse("7"))
