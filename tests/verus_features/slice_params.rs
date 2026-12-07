// Phase 5b: &[T] / &mut [T] slice parameters with offsets accept both Vec and array bases.
use vstd::prelude::*;
verus! {
fn win_set(b: &mut [u8], off: usize, len: usize, i: usize, v: u8)
    requires off + len <= old(b)@.len(), i < len,
    ensures final(b)@.len() == old(b)@.len(), final(b)@ == old(b)@.update((off + i) as int, v),
{
    b[off + i] = v;
}
fn sum(b: &[u64], off: usize, len: usize) -> (r: u64)
    requires off + len <= b@.len(), forall|j: int| 0 <= j < b@.len() ==> b@[j] < 100, len < 1000,
{
    let mut t: u64 = 0;
    let mut i: usize = 0;
    while i < len
        invariant i <= len, off + len <= b@.len(), t <= 100 * i, len < 1000, forall|j: int| 0 <= j < b@.len() ==> b@[j] < 100,
        decreases len - i,
    {
        t = t + b[off + i];
        i = i + 1;
    }
    t
}
fn main() {
    let mut v: Vec<u8> = vec![1, 2, 3];
    win_set(v.as_mut_slice(), 1, 2, 0, 9);
    assert(v@[1] == 9 && v@[0] == 1);
    let mut a: [u8; 3] = [1, 2, 3];
    win_set(&mut a, 0, 3, 2, 7);
    assert(a@[2] == 7);
    let w: Vec<u64> = vec![1, 2];
    let s = sum(w.as_slice(), 0, 2);
    let arr: [u64; 2] = [5, 6];
    let s2 = sum(&arr, 0, 2);
}
}
