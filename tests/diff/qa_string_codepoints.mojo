# check-flags: --wrapping
# String.codepoints() and codepoint_slices(): exact decoding at run time (1- to 4-byte characters); proofs know
# the count (count_cp).
def main():
    var s = String("aé€😀z")
    var n = 0
    for c in s.codepoints():
        print(c.to_u32(), c.utf8_byte_length())
        n += 1
    for piece in s.codepoint_slices():
        print(piece, piece.byte_length())
    print(n, s.count_codepoints())
