# verus-test: examples/guide/lib_examples.rs
# verus-expect: ok
# Partial port: only the Vec examples (test_vec1, test_vec2, has_five_sorted_numbers). The Seq/Set/
# Map/ISet/IMap literal and constructor examples, extensional equality, lemma_len_intersect and the
# spec_fn adder have no Mojo counterpart. In test_vec2, `v@ =~= seq![...]` and `v@[2..4] =~= ...`
# are stated elementwise.
def test_vec1():
    var v: List[UInt32] = []
    v.append(0)
    v.append(10)
    v.append(20)
    v.append(30)
    v.append(40)
    prove(len(v) == 5)
    prove(v[2] == 20)
    prove(v[3] == 30)
    v[2] = 21
    prove(v[2] == 21)
    prove(v[3] == 30)


@spec
def has_five_sorted_numbers(s: List[UInt32]) -> Bool:
    return len(s) == 5 and s[0] <= s[1] and s[1] <= s[2] and s[2] <= s[3] and s[3] <= s[4]


def test_vec2():
    var v: List[UInt32] = []
    v.append(0)
    v.append(10)
    v.append(20)
    v.append(30)
    v.append(40)
    v[2] = 21
    prove(len(v) == 5 and v[0] == 0 and v[1] == 10 and v[2] == 21 and v[3] == 30 and v[4] == 40)
    prove(v[2] == 21)
    prove(v[3] == 30)
    prove(v[2] == 21 and v[3] == 30)
    prove(has_five_sorted_numbers(v))


def main():
    pass
