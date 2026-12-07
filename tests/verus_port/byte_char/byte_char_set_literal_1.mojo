# verus-test: byte_char.rs::byte_char_set_literal_1
# verus-expect: ok
# `b' '` is `UInt8(ord(" "))`; `set![..]` is a ghost set literal; `=~=` is `==`. The escaped
# `b'\xff'` has no Mojo character form, so it is the integer `UInt8(0xFF)`.
@proof
def singleton():
    var s1 = ghost({UInt8(ord(" "))})
    var s2 = ghost({UInt8(0x20)})
    prove(s1 == s2)


@proof
def escaped_singleton():
    var s1 = ghost({UInt8(0xFF)})
    var s2 = ghost({UInt8(255)})
    prove(s1 == s2)
