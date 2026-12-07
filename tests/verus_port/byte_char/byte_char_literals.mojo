# verus-test: byte_char.rs::byte_char_literals
# verus-expect: ok
# Mojo has no byte-character literals: `b'c'` is `UInt8(ord("c"))` (`ord` is evaluated at compile
# time for a literal); Rust `const X: u8` is a Mojo `comptime` value.
comptime ZERO: UInt8 = UInt8(ord("\x00"))
comptime SPACE: UInt8 = UInt8(ord(" "))
comptime GREATER_THAN: UInt8 = UInt8(ord(">"))
comptime MAX: UInt8 = 0xFF  # `b'\xff'`: "\xff" is not a one-byte Mojo string


@proof
def values():
    prove(UInt8(ord("\x00")) == UInt8(0))
    prove(UInt8(ord(" ")) == UInt8(0x20))
    prove(UInt8(ord(">")) == UInt8(0x3E))

    prove(ZERO == UInt8(0))
    prove(SPACE == UInt8(0x20))
    prove(GREATER_THAN == UInt8(0x3E))
    prove(MAX == UInt8(255))


@ensures(result == (d == UInt8(0x20) or d == UInt8(0x3E)))
def is_separator(d: UInt8) -> Bool:
    return d == UInt8(ord(" ")) or d == UInt8(ord(">"))
