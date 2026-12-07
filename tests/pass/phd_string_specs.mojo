# Phase D: the String models' specifications are usable in proofs (justification widths, repetition length,
# prefix removal).


@requires(s.byte_length() <= 5)
@ensures(result.byte_length() == 5)
def pad5(s: String) -> String:
    return s.ascii_rjust(5, "0")


@requires(s.byte_length() < 100)
@ensures(result.byte_length() == 3 * s.byte_length())
def triple(s: String) -> String:
    return s * 3


@ensures(result.byte_length() <= s.byte_length())
def drop_tag(s: String) -> String:
    return String(s.removeprefix("tag:").removesuffix(";"))


@ensures(result == (s.byte_length() > 0))
def digits_nonempty(s: String) -> Bool:
    if s.is_ascii_digit():
        return True
    return s.byte_length() > 0 and not s.is_ascii_digit()


def main() raises:
    print(pad5("42"), triple("ab"), drop_tag("tag:x;"), digits_nonempty("12"))
