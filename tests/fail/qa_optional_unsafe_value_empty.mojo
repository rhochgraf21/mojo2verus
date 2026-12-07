# expect-stage: verus
# expect-error: unwrap
# check-flags: --wrapping
# `unsafe_value()` is unchecked in Mojo (undefined on an empty Optional); here non-emptiness is an obligation.
def get(x: Optional[Int]) -> Int:
    return x.unsafe_value()


def main():
    print(get(Optional(3)))
