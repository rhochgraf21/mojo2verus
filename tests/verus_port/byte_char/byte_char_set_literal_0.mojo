# verus-test: byte_char.rs::byte_char_set_literal_0
# verus-expect: ok
# `set![]: Set<u8>` is a ghost `Set[UInt8]()`; `=~=` is `==` (extensional in specs).
@proof
def empty():
    var s1 = ghost(Set[UInt8]())
    var s2 = ghost(Set[UInt8]())
    prove(s1 == s2)
