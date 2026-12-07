# check-flags: --wrapping
# Stdlib member constants: String's character classes (evaluated from the stdlib's comptime definitions, so
# long literals too) and integer MAX/MIN/MAX_FINITE/MIN_FINITE.
def main():
    print(String.ASCII_LOWERCASE, String.DIGITS, String.HEX_DIGITS, String.OCT_DIGITS)
    print(String.ASCII_LETTERS, String.PRINTABLE.byte_length())
    print(String.PUNCTUATION)
    var p = String.PRINTABLE
    print(p)
    print(Int32.MAX, Int32.MIN, UInt8.MAX, Int64.MIN_FINITE, Int.MAX, Int.MIN, UInt.MAX, UInt16.MAX_FINITE)
    var d = String.DIGITS
    prove(d.byte_length() == 10)
