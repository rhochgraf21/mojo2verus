# verus-test: exec_closures.rs::closure_edition2021
# verus-expect: ok
# Rust editions have no Mojo counterpart; both edition cases port to the same program.
def ghost_capture_panics2():
    var expected = ghost(UInt64(1))

    @ensures(result == expected)
    def _closure() -> UInt64:
        return 1
