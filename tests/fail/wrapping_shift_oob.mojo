# expect-error: precondition not satisfied
# Over-wide shifts are undefined in Mojo even under @wrapping.
@wrapping
def sh(x: Int, s: Int) -> Int:
    return x << s
