# check-flags: --wrapping
# Codepoint initializers (UInt8, one-character literal, unsafe_unchecked_codepoint=), imported explicitly from
# their home module.
from std.collections.string.codepoint import Codepoint


def main():
    var x = Codepoint(65)
    var b: UInt8 = 200
    var y = Codepoint(b)
    var z = Codepoint("é")
    var w = Codepoint(unsafe_unchecked_codepoint=UInt32(0x20AC))
    print(x.to_u32(), x.is_ascii(), y.to_u32(), y.is_ascii(), z.to_u32(), w.to_u32(), w.utf8_byte_length())
    prove(x.is_ascii_upper())
