# expect-error: precondition not satisfied
# Mojo aborts on .value() of an empty Optional; Verus must prove it is present.
def get(o: Optional[Int]) -> Int:
    return o.value()
