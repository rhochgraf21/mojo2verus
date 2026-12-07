# expect-error: `len(String/StringSlice)` is not supported
# expect-stage: mojo
def n(s: String) -> Int:
    return len(s)
