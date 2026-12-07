# expect-stage: verus
# The value an ArcPointer shares is opaque to proofs: after `p[] = 5`, nothing is known about `p[]` (another
# copy of the pointer may have written it), so this assertion fails verification.

from std.memory import ArcPointer


def main():
    var p = ArcPointer(0)
    p[] = 5
    var v = p[]
    assert v == 5
    print(v)
