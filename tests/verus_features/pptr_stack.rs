// Phase 5d: vstd simple_pptr nodes in a Tracked ghost-state struct (ghost Seq of pointers, tracked Map of
// permissions), with ghost keys bound before `borrow_mut()` (Rust borrow rules).
use vstd::prelude::*;
use vstd::simple_pptr;
use vstd::simple_pptr::PPtr;
verus! {
#[derive(Clone, Copy)]
pub struct Node { pub value: i64, pub next: Option<PPtr<Node>> }

pub tracked struct GS {
    pub ghost ptrs: Seq<PPtr<Node>>,
    pub tracked perms: Map<int, simple_pptr::PointsTo<Node>>,
}
impl GS {
    pub proof fn new() -> (tracked r: GS)
        ensures r.ptrs == Seq::<PPtr<Node>>::empty(), r.perms == Map::<int, simple_pptr::PointsTo<Node>>::empty(),
    {
        GS { ptrs: Seq::empty(), perms: Map::tracked_empty() }
    }
}

pub struct Stack { pub head: Option<PPtr<Node>>, pub gs: Tracked<GS> }

impl Stack {
    // node i (from the bottom) is ptrs[i]; its permission is perms[i]; head is the top; next links downwards
    pub open spec fn wf(&self) -> bool {
        &&& forall|i: int| 0 <= i < self.gs@.ptrs.len() ==> #[trigger] self.gs@.perms.contains_key(i)
        &&& forall|i: int| 0 <= i < self.gs@.ptrs.len() ==> (#[trigger] self.gs@.perms[i]).pptr() == self.gs@.ptrs[i]
            && self.gs@.perms[i].is_init()
            && self.gs@.perms[i].value().next == (if i == 0 { None::<PPtr<Node>> } else { Some(self.gs@.ptrs[i - 1]) })
        &&& self.head == (if self.gs@.ptrs.len() == 0 { None::<PPtr<Node>> } else { Some(self.gs@.ptrs.last()) })
    }
    pub fn new() -> (s: Stack) ensures s.wf(), s.gs@.ptrs.len() == 0 {
        Stack { head: None, gs: Tracked(GS::new()) }
    }
    pub fn push(&mut self, v: i64)
        requires old(self).wf(),
        ensures final(self).wf(), final(self).gs@.ptrs.len() == old(self).gs@.ptrs.len() + 1,
    {
        let (p, Tracked(perm)) = PPtr::<Node>::new(Node { value: v, next: self.head });
        proof {
            let n = self.gs@.ptrs.len() as int;
            self.gs.borrow_mut().perms.tracked_insert(n, perm);
            self.gs.borrow_mut().ptrs = self.gs@.ptrs.push(p);
        }
        self.head = Some(p);
    }
    pub fn pop(&mut self) -> (r: i64)
        requires old(self).wf(), old(self).gs@.ptrs.len() > 0,
        ensures final(self).wf(), final(self).gs@.ptrs.len() == old(self).gs@.ptrs.len() - 1,
    {
        let p = self.head.unwrap();
        let ghost k = (self.gs@.ptrs.len() - 1) as int;
        let tracked perm = self.gs.borrow_mut().perms.tracked_remove(k);
        let node = p.into_inner(Tracked(perm));
        proof { self.gs.borrow_mut().ptrs = self.gs@.ptrs.drop_last(); }
        self.head = node.next;
        node.value
    }
}
fn main() {
    let mut s = Stack::new();
    s.push(1);
    s.push(2);
    let x = s.pop();
}
}
