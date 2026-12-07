# verus-test: basic.rs::test_requires3
# verus-expect: fail 1
# proof_note attributes dropped (no Mojo counterpart; they only label diagnostics).
# exec fn with `int` params -> @proof def.
@proof
@requires(a <= b)
@requires(b <= c)
def test_requires1(a: int, b: int, c: int):
    prove(a <= c)


@proof
def test_requires3(a: int, b: int, c: int):
    assume(a <= b)
    assume(b <= c)
    use_lemma(test_requires1(a + a, b + b, c + c))
    use_lemma(test_requires1(a + c, b + b, c + c))  # FAILS
