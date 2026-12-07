# verus-test: char.rs::typ_invariant_issue2876
# verus-expect: ok
# `&mut char` is a `mut c: Codepoint` argument; `c as u32` / `c as int` is `c.to_u32()`.
@ensures(c.to_u32() == Codepoint.ord("A").to_u32())
def foo(mut c: Codepoint):
    c = Codepoint.ord("A")


def test_foo():
    var c = Codepoint.ord("a")
    foo(c)

    prove(0 <= c.to_u32())
    prove(c.to_u32() <= 0x10FFFF)
    prove(c.to_u32() <= 0xD7FF or c.to_u32() >= 0xE000)
