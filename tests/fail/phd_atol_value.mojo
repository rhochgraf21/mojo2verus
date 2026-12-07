# expect-stage: verus
# atol's result is the parsed value, nothing more: claiming it is non-negative must fail ("-5" parses).


@ensures(result >= 0)
def parse(s: String) raises -> Int:
    return atol(s)


def main() raises:
    print(parse("7"))
