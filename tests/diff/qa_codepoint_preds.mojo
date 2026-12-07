# check-flags: --wrapping
# Codepoint predicates (observed sets: posix space includes 28-30, python space adds 133, 8232, 8233) and
# utf8_byte_length.
def show(c: Codepoint):
    print(c.to_u32(), c.is_ascii(), c.is_ascii_digit(), c.is_ascii_lower(), c.is_ascii_upper(), c.is_ascii_printable(), c.is_posix_space(), c.is_python_space(), c.utf8_byte_length())


def main():
    show(Codepoint.ord(" "))
    show(Codepoint.ord("\t"))
    show(Codepoint.ord("\x1c"))
    show(Codepoint.ord("0"))
    show(Codepoint.ord("Z"))
    show(Codepoint.ord("a"))
    show(Codepoint.ord("~"))
    show(Codepoint.ord("é"))
    show(Codepoint.ord("€"))
    show(Codepoint.ord(" "))
