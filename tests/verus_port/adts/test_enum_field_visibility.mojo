# verus-test: adts.rs::test_enum_field_visibility
# verus-expect: ok
# `enum E { One(u64), Two(u64) }` repeats a payload type, so it is a struct with a tag and the shared
# payload; `is_One()` -> `tag == E.ONE`, `get_One_0()` -> `f0`.
@fieldwise_init
struct E(Copyable):
    var tag: Int
    var f0: UInt64

    comptime ONE = 0
    comptime TWO = 1

    @spec
    def is_One_le(self, v: UInt64) -> Bool:
        return self.tag == E.ONE and self.f0 <= v
