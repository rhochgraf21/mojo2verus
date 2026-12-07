# pop_count / count_trailing_zeros in specifications (the prelude's model of a typed argument's bit pattern) and
# the proved prelude lemmas that relate them to bit tests and division: lemma_popc_bits64, lemma_ctz64(_neg).
from std.bit import pop_count, count_trailing_zeros


@ensures(Int(result) == m2v_bitcount64(w, 64))
def popc(w: Int64) -> Int64:
    use_lemma(lemma_popc_bits64(w))
    return pop_count(w)


@requires(x > 0)
@ensures(result < 64 and (x // 2 ** result) % 2 == 1 and x == (x // 2 ** result) * 2 ** result)
def ctz(x: UInt64) -> UInt64:
    use_lemma(lemma_ctz64(x))
    return count_trailing_zeros(x)


@requires(x < 0 and x > -1000)
@ensures(result == count_trailing_zeros(Int(-x)))
def ctz_neg(x: Int) -> Int:
    use_lemma(lemma_ctz64_neg(x))
    return count_trailing_zeros(x)


def main():
    print(popc(255), ctz(UInt64(40)), ctz_neg(-12))
