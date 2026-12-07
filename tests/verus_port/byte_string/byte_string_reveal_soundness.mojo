# verus-test: byte_string.rs::byte_string_reveal_soundness
# verus-expect: fail 2
# `b"..."` is `"...".as_bytes()` (a `Span[Byte]`); `reveal_byteslit` has no counterpart (Mojo
# literals are transparent); `b'X'` is the integer 0x58.
def wrong_byte():
    var bytes = "RIFF".as_bytes()
    prove(bytes[1] == UInt8(0x58))  # FAILS


def wrong_length():
    var bytes = "\x00\x00\x02\x00".as_bytes()
    prove(len(bytes) == 5)  # FAILS
