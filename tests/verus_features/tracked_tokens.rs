// Phase 5c: tracked structs with ghost fields, proof constructors/methods, Tracked<&T>/Tracked<&mut T>/Tracked<T>
// arguments and results, and vstd::cell::PCell (the deprecated cell Verus's own tests use).
#![allow(deprecated)]
use vstd::prelude::*;
use vstd::cell::*;
verus! {
pub tracked struct Ticket {
    pub ghost n: int,
}
impl Ticket {
    pub proof fn new(n: int) -> (tracked t: Ticket)
        ensures t.n == n,
    {
        Ticket { n }
    }
    pub proof fn redeem(tracked self)
        requires self.n > 0,
    {
    }
    pub proof fn bump(tracked &mut self)
        ensures final(self).n == old(self).n + 1,
    {
        self.n = self.n + 1;
    }
}
fn use_it(Tracked(t): Tracked<&Ticket>) -> (r: u64)
    requires t.n == 3,
{
    7
}
fn take_it(Tracked(t): Tracked<Ticket>)
    requires t.n > 0,
{
    proof { t.redeem(); }
}
fn mk() -> (r: Tracked<Ticket>)
    ensures r@.n == 3,
{
    Tracked(Ticket::new(3))
}
fn bumpit(Tracked(t): Tracked<&mut Ticket>)
    ensures final(t).n == old(t).n + 1,
{
    proof { t.bump(); }
}
fn main() {
    let tracked mut t = Ticket::new(2);
    proof { t.bump(); }
    let x = use_it(Tracked(&t));
    bumpit(Tracked(&mut t));
    assert(t.n == 4);
    take_it(Tracked(t));
    let Tracked(u) = mk();
    proof { u.redeem(); }
    let (cell, Tracked(mut perm)) = PCell::<u32>::empty();
    cell.put(Tracked(&mut perm), 5);
    assert(perm.value() == 5);
    let v = cell.take(Tracked(&mut perm));
    assert(v == 5 && perm.is_uninit());
}
}
