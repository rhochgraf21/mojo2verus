# verus-test: byte_char.rs::byte_char_seq_literals
# verus-expect: ok
# `b'c'` is `UInt8(ord("c"))`; `seq![..]` is a ghost list literal; `s.index(i)` is `s[i]`.
@proof
def ascii():
    var s = ghost([UInt8(ord("R")), UInt8(ord("I")), UInt8(ord("F")), UInt8(ord("F"))])

    prove(len(s) == 4)
    prove(s[0] == UInt8(0x52))
    prove(s[1] == UInt8(0x49))
    prove(s[2] == UInt8(0x46))
    prove(s[3] == UInt8(0x46))


@proof
def escaped():
    var s = ghost([UInt8(ord("\x00")), UInt8(ord(" ")), UInt8(ord(">")), UInt8(0xFF)])

    prove(s[0] == UInt8(0))
    prove(s[1] == UInt8(0x20))
    prove(s[2] == UInt8(0x3E))
    prove(s[3] == UInt8(255))


@proof
def comma_at_end():
    var s = ghost([UInt8(ord("R")), UInt8(ord("I")), UInt8(ord("F")), UInt8(ord("F")),])
    prove(len(s) == 4)
    prove(s[2] == UInt8(0x46))
