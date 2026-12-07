# `prove(forall(...), by=lemma(...))` must not prove more than the lemma gives: here the lemma is about a + 1, not
# a + 2.
@proof
@ensures(x + 1 > x)
def lemma_succ(x: Int):
    pass


def main():
    prove(forall(Int, lambda x: x + 2 < x), by=lemma_succ(x))
    print(1)
