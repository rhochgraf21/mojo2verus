# verus-test: byte_string.rs::byte_string_reveal_contents
# verus-expect: ok
# Mojo has no byte-string literals: `b"..."` (valid UTF-8 contents) is `"...".as_bytes()`, a
# `Span[Byte]`; `bytes@` is the byte sequence; `reveal_byteslit` has no counterpart (Mojo literals are
# transparent). `b'R'` is the integer 0x52. `seq![..]` is a list literal; `=~=` is `==`.
comptime ICON_PATTERN = "\x00\x00\x02\x00"


def direct_array_reference():
    var bytes = "RIFF".as_bytes()

    prove(len(bytes) == 4)
    prove(bytes == [UInt8(0x52), UInt8(0x49), UInt8(0x46), UInt8(0x46)])


def direct_slice_reference():
    var bytes = "\x00\x00\x02\x00".as_bytes()

    prove(len(bytes) == 4)
    prove(bytes == [UInt8(0), UInt8(0), UInt8(2), UInt8(0)])


def constant_array_reference():
    prove(len(ICON_PATTERN.as_bytes()) == 4)
    prove(ICON_PATTERN.as_bytes() == [UInt8(0), UInt8(0), UInt8(2), UInt8(0)])
