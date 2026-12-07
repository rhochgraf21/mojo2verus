# verus-test: examples/atomic_increment.rs
# verus-expect: ok
# Partial port: increment_bad and call_increment_bad. increment_good, call_increment_good_sync and
# call_increment_good_inv are omitted: they use atomic update specs (`atomically (atomic_update) { .. }`,
# `try_open_atomic_update!`, `atomically loop |update|`) and open-invariant credits, which m2v does not model.
# `old(perm)@.patomic` / `.value` are `perm.patomic()` / `perm.value()`; `wrapping_add(1)` is a `@wrapping`
# `+ 1` (spec: the truncating cast `UInt64(e)`); `final(perm)` is the postcondition's `perm`.
from m2v import PAtomicU64, PermissionU64


@wrapping
@requires(perm.patomic() == var_.id())
@ensures(perm.patomic() == old(perm).patomic())
@ensures(perm.value() == UInt64(old(perm).value() + 1))
@ensures(result == old(perm).value())
def increment_bad(var_: PAtomicU64, mut perm: PermissionU64) -> UInt64:
    var curr = var_.load(perm)
    var_.store(perm, curr + 1)
    return curr


def call_increment_bad():
    var perm = PermissionU64()
    var var_ = PAtomicU64(perm, 6)
    _ = increment_bad(var_, perm)


def main():
    call_increment_bad()
