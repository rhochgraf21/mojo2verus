use vstd::prelude::*;
verus! {
#[derive(PartialEq, Eq, Structural, Clone, Copy)]
pub enum V2 { V0(i64), V1(bool) }

impl V2 {
    pub fn get_0(&self) -> (r: i64)
        requires *self is V0,
        ensures r == self->V0_0,
    {
        match self { V2::V0(x) => *x, _ => unreached() }
    }
    pub fn replace_1_0(&mut self, x: bool) -> (r: i64)
        requires *self is V0,
        ensures *final(self) == V2::V1(x), r == old(self)->V0_0,
    {
        let r = match self { V2::V0(y) => *y, _ => unreached() };
        *self = V2::V1(x);
        r
    }
}

pub enum W { V0(Vec<i64>), V1(i64) }
impl W {
    pub fn get_0(&self) -> (r: &Vec<i64>)
        requires *self is V0,
        ensures *r == self->V0_0,
    {
        match self { W::V0(x) => x, _ => unreached() }
    }
    pub fn take_0(self) -> (r: Vec<i64>)
        requires self is V0,
        ensures r == self->V0_0,
    {
        match self { W::V0(x) => x, _ => unreached() }
    }
}

fn isa(v: V2) -> (r: bool) ensures r == (v is V0) {
    match v { V2::V0(_) => true, _ => false }
}

fn test() {
    let mut v = V2::V0(3);
    assert(v is V0);
    let a = v.get_0();
    assert(a == 3);
    let w = V2::V1(false);
    let e = v == w;
    assert(!e);
    let old = v.replace_1_0(true);
    assert(old == 3);
    assert(v == V2::V1(true));
    let b = isa(V2::V0(1));
    assert(b);
    let mut ww = W::V0(Vec::new());
    let r = ww.get_0();
    assert(r@.len() == 0);
    let old_w = ww;
    ww = W::V1(5);
    let got = old_w.take_0();
    assert(got@.len() == 0);
    assert(ww is V1);
}
fn main() {}
}
