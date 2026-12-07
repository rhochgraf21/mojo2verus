# verus-test: byte_string.rs::byte_string_edge_cases
# verus-expect: ok
# Partial port: `non_utf8` is omitted (`b"\x00\x80\xfe\xff"` is not valid UTF-8, and Mojo string
# literals are UTF-8: `"\xff"` is U+00FF, two bytes). `b".."` is `"..".as_bytes()` (a `Span[Byte]`; the
# contents are valid UTF-8), `br".."` is `r"..".as_bytes()`; `reveal_byteslit` has no counterpart (Mojo
# literals are transparent); `bytes@ =~= seq![..]` is `bytes == [..]`; `b'X'` is its byte value.
def empty():
    var bytes = "".as_bytes()
    prove(len(bytes) == 0)


def raw():
    var bytes = r"RIFF".as_bytes()
    prove(bytes == [UInt8(0x52), UInt8(0x49), UInt8(0x46), UInt8(0x46)])


def escapes():
    var bytes = "\n\r\t\\\"".as_bytes()
    prove(bytes == [UInt8(0x0A), UInt8(0x0D), UInt8(0x09), UInt8(0x5C), UInt8(0x22)])
