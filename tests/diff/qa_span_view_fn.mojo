# check-flags: --wrapping
# A function returning `Span(param)` with an inferred origin (`ref[origin] list`, `origin: Origin[mut=is_mutable]`):
# a call denotes the argument's span, passed to a Span argument or discarded; the function itself is not emitted.

def to_byte_span[is_mutable: Bool, //, origin: Origin[mut=is_mutable]](ref[origin] list: List[Byte]) -> Span[Byte, origin]:
    return Span(list)


def total(s: Span[Byte, _]) -> Int:
    var t = 0
    for b in s:
        t += Int(b)
    return t


def main():
    var list: List[Byte] = [1, 2, 3]
    _ = to_byte_span(list)
    print(total(to_byte_span(list)))
