# expect-error: precondition not satisfied
# `1 << 64` is undefined in Mojo (observed garbage), so shifts need 0 <= s < 64 (P3).
def shl(s: Int) -> Int:
    var one = 1
    return one << s
