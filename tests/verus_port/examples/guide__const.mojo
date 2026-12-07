# verus-test: examples/guide/const.rs
# verus-expect: ok
# Partial port: `const ONE: u8` (used in spec and exec code) and the FOO/BAR/G constant chain
# are Mojo `comptime` values. Omitted: `spec const`, `exec const` with ensures/bodies, `const fn`
# with ensures, `when_used_as_spec` and the usize layout declaration.
comptime ONE: UInt8 = 1


@requires(x < 0xFF)
@ensures(result == x + ONE)
def add_one(x: UInt8) -> UInt8:
    return x + ONE


comptime FOO: UInt8 = 4
comptime BAR: UInt8 = FOO
comptime BAR_PLUS_ONE: UInt8 = BAR + 1
comptime G: UInt8 = BAR_PLUS_ONE * BAR


def main():
    pass
