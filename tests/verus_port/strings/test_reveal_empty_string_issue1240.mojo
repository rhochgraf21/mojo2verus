# verus-test: strings.rs::test_reveal_empty_string_issue1240
# verus-expect: fail 1
# `res@ =~= seq![]` is `res.byte_length() == 0`.
def test():
    var res = String("")
    prove(res.byte_length() == 0)


def test2():
    var res = String("")
    prove(res.byte_length() == 0)
    prove(False)  # FAILS
