# expect-stage: verus
# expect-error: precondition not satisfied
# expect-mojo: 7
# check-flags: --wrapping
# chr() of a surrogate is not a valid codepoint: an obligation.
def main():
    print(chr(0xD800))
