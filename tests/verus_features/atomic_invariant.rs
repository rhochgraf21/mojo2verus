// Phase 5e: a generated InvariantPredicate calling a spec function, AtomicInvariant::new, and
// open_atomic_invariant! with one atomic step per opening (compare_exchange results read after the block).
#![allow(non_camel_case_types)]
use vstd::prelude::*;
use vstd::atomic::*;
use vstd::invariant::*;
verus! {
pub open spec fn counter_inv(k: AtomicCellId, p: PermissionU64) -> bool {
    p.view().patomic == k && p.view().value <= 100
}
pub struct M2vPred_counter_inv;
impl InvariantPredicate<AtomicCellId, PermissionU64> for M2vPred_counter_inv {
    open spec fn inv(k: AtomicCellId, v: PermissionU64) -> bool { counter_inv(k, v) }
}

fn bump(a: &PAtomicU64, Tracked(inv): Tracked<&AtomicInvariant<AtomicCellId, PermissionU64, M2vPred_counter_inv>>) -> (r: u64)
    requires inv.constant() == a.id(),
    ensures r <= 100,
{
    let v;
    open_atomic_invariant!(inv => perm => {
        v = a.load(Tracked(&perm));
    });
    if v < 100 {
        let res;
        open_atomic_invariant!(inv => perm => {
            res = a.compare_exchange(Tracked(&mut perm), v, v + 1);
        });
        let ok = res.is_ok();
    }
    v
}

fn main() {
    let (a, Tracked(perm)) = PAtomicU64::new(0);
    let tracked inv = AtomicInvariant::<_, _, M2vPred_counter_inv>::new(a.id(), perm, 0);
    let x = bump(&a, Tracked(&inv));
    let y = bump(&a, Tracked(&inv));
    assert(x <= 100);
}
}
