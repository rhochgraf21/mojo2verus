# verus-test: byte_char.rs::byte_char_set_literal_2
# verus-expect: ok
# `b' '` is `UInt8(ord(" "))`; `set![..]` is a ghost set literal; `=~=` is `==`; `s.contains(x)` is `x in s`.
@proof
def two_elements():
    var s1 = ghost({UInt8(ord(" ")), UInt8(ord(">"))})
    var s2 = ghost({UInt8(ord(">")), UInt8(ord(" "))})

    prove(s1 == s2)
    prove(UInt8(0x20) in s1)
    prove(UInt8(0x3E) in s1)


@proof
def comma_at_end():
    var s1 = ghost({UInt8(ord(" ")), UInt8(ord(">")),})
    var s2 = ghost({UInt8(ord(">")), UInt8(ord(" ")),})
    prove(s1 == s2)
