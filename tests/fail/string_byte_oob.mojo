# expect-error: precondition not satisfied
def last(s: String) -> UInt8:
    return s.as_bytes()[s.byte_length()]
