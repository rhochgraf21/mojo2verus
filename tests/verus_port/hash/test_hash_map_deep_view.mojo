# verus-test: hash.rs::test_hash_map_deep_view
# verus-expect: ok
# `HashMap<u64, Vec<bool>>` is `Dict[UInt64, List[Bool]]`; `m[k]@` and `m.deep_view()[k]` are both
# `m[k]` in specs (a Map to Seq views); `seq![true]` is `[True]`.
from std.collections import Dict


@requires(k in m)
@requires(m[k] == [True])
def test(m: Dict[UInt64, List[Bool]], k: UInt64):
    prove(m[k] == [True])
