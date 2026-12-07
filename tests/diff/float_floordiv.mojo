# Float `//` is `floor(x / y)` (batch 3, docs/semantics-facts.md); floats are opaque to proofs. (Was a rejection test
# before float `//` was modeled.)
def f(x: Float64) -> Float64:
    return x // 2.0


def main():
    print(f(3.0))
