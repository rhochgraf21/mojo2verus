"""Verified Span helpers (Phase 5b). A Mojo `Span` is a window `(base, off, len)` over a slice of its base List
or Array: element reads and writes, `copy_from`, `reverse` and `fill` act on the base inside the window and
leave the rest unchanged. Every function here is verified (no `external_body`)."""

SPANS = r"""
pub open spec fn span_ok(n: int, off: i64, len: i64) -> bool {
    0 <= off && 0 <= len && off + len <= n && n <= i64::MAX
}

pub open spec fn span_view<T>(b: Seq<T>, off: i64, len: i64) -> Seq<T> {
    b.subrange(off as int, off + len)
}

/// A base element inside a window is the window's element (lets facts about `s[j]` reach `xs[off + j]`).
pub broadcast proof fn lemma_span_view_index<T>(b: Seq<T>, off: i64, len: i64, k: int)
    requires 0 <= off, 0 <= len, off + len <= b.len(), off <= k < off + len,
    ensures #![trigger span_view(b, off, len), b[k]] span_view(b, off, len)[k - off] == b[k],
{
}

/// A window over the whole base is the base.
pub broadcast proof fn lemma_span_view_whole<T>(b: Seq<T>, off: i64, len: i64)
    requires off == 0, len == b.len(),
    ensures #[trigger] span_view(b, off, len) == b,
{
    assert(b.subrange(0, b.len() as int) =~= b);
}

/// `s[i]`: Mojo aborts unless `0 <= i < len(s)`.
pub fn m2v_span_get<T: Copy>(b: &[T], off: i64, len: i64, i: i64) -> (r: T)
    requires span_ok(b@.len() as int, off, len), 0 <= i < len,
    ensures r == b@[off + i], r == span_view(b@, off, len)[i as int],
{
    b[(off + i) as usize]
}

/// `s[i]` of a Span of Strings: a copy of the element.
pub fn m2v_span_get_str(b: &[MString], off: i64, len: i64, i: i64) -> (r: MString)
    requires span_ok(b@.len() as int, off, len), 0 <= i < len,
    ensures r@ == b@[off + i]@, r@ == span_view(b@, off, len)[i as int]@,
{
    b[(off + i) as usize].m2v_copy()
}

/// `s[i] = v`
pub fn m2v_span_set<T>(b: &mut [T], off: i64, len: i64, i: i64, v: T)
    requires span_ok(old(b)@.len() as int, off, len), 0 <= i < len,
    ensures
        // (stated so that a call whose precondition fails changes nothing: one error, not a frame error too)
        final(b)@ == if 0 <= i < len { old(b)@.update(off + i, v) } else { old(b)@ },
        0 <= i < len ==> span_view(final(b)@, off, len) == span_view(old(b)@, off, len).update(i as int, v),
{
    b[(off + i) as usize] = v;
    proof { assert(span_view(final(b)@, off, len) =~= span_view(old(b)@, off, len).update(i as int, v)); }
}

/// `xs[a:b]` (and `s.unsafe_subspan`): Mojo aborts (or is undefined) unless `0 <= a <= b <= len`.
pub fn m2v_span_sub(len: i64, a: i64, b: i64) -> (r: i64)
    requires 0 <= a <= b <= len,
    ensures r == b - a,
{
    b - a
}

/// `dst.copy_from(src)`: the lengths must match (an obligation).
pub fn m2v_span_copy_from<T: Copy>(d: &mut [T], doff: i64, dlen: i64, s: &[T], soff: i64, slen: i64)
    requires span_ok(old(d)@.len() as int, doff, dlen), span_ok(s@.len() as int, soff, slen), dlen == slen,
    ensures
        final(d)@.len() == old(d)@.len(),
        forall|j: int| 0 <= j < old(d)@.len() ==> #[trigger] final(d)@[j] ==
            if doff <= j < doff + dlen { s@[soff + (j - doff)] } else { old(d)@[j] },
{
    let mut k: i64 = 0;
    while k < dlen
        invariant
            0 <= k <= dlen, dlen == slen, span_ok(old(d)@.len() as int, doff, dlen),
            span_ok(s@.len() as int, soff, slen), d@.len() == old(d)@.len(),
            forall|j: int| 0 <= j < old(d)@.len() ==> #[trigger] d@[j] ==
                if doff <= j < doff + k { s@[soff + (j - doff)] } else { old(d)@[j] },
        decreases dlen - k,
    {
        let v = s[(soff + k) as usize];
        d[(doff + k) as usize] = v;
        k = k + 1;
    }
}

/// `s.fill(v)`
pub fn m2v_span_fill<T: Copy>(b: &mut [T], off: i64, len: i64, v: T)
    requires span_ok(old(b)@.len() as int, off, len),
    ensures
        final(b)@.len() == old(b)@.len(),
        forall|j: int| 0 <= j < old(b)@.len() ==> #[trigger] final(b)@[j] ==
            if off <= j < off + len { v } else { old(b)@[j] },
{
    let mut k: i64 = 0;
    while k < len
        invariant
            0 <= k <= len, span_ok(old(b)@.len() as int, off, len), b@.len() == old(b)@.len(),
            forall|j: int| 0 <= j < old(b)@.len() ==> #[trigger] b@[j] ==
                if off <= j < off + k { v } else { old(b)@[j] },
        decreases len - k,
    {
        b[(off + k) as usize] = v;
        k = k + 1;
    }
}
"""


def win_eq(et: str) -> tuple[str, str]:
    """`s == t` on two windows of integer/Bool elements."""
    name = f"m2v_span_eq_{et}"
    return name, f"""pub fn {name}(a: &[{et}], ao: i64, al: i64, b: &[{et}], bo: i64, bl: i64) -> (r: bool)
    requires span_ok(a@.len() as int, ao, al), span_ok(b@.len() as int, bo, bl),
    ensures r == (span_view(a@, ao, al) == span_view(b@, bo, bl)),
{{
    if al != bl {{
        proof {{ assert(span_view(a@, ao, al).len() != span_view(b@, bo, bl).len()); }}
        return false;
    }}
    let mut i: i64 = 0;
    while i < al
        invariant 0 <= i <= al, al == bl, span_ok(a@.len() as int, ao, al), span_ok(b@.len() as int, bo, bl),
            forall|j: int| 0 <= j < i ==> #[trigger] span_view(a@, ao, al)[j] == span_view(b@, bo, bl)[j],
        decreases al - i,
    {{
        if a[(ao + i) as usize] != b[(bo + i) as usize] {{
            proof {{ assert(span_view(a@, ao, al)[i as int] != span_view(b@, bo, bl)[i as int]); }}
            return false;
        }}
        i = i + 1;
    }}
    proof {{ assert(span_view(a@, ao, al) =~= span_view(b@, bo, bl)); }}
    true
}}
"""


def win_contains(et: str) -> tuple[str, str]:
    """`x in s` on a window of integer/Bool elements."""
    name = f"m2v_span_contains_{et}"
    return name, f"""pub fn {name}(b: &[{et}], off: i64, len: i64, x: {et}) -> (r: bool)
    requires span_ok(b@.len() as int, off, len),
    ensures r == span_view(b@, off, len).contains(x),
{{
    let mut i: i64 = 0;
    while i < len
        invariant 0 <= i <= len, span_ok(b@.len() as int, off, len),
            forall|j: int| 0 <= j < i ==> #[trigger] span_view(b@, off, len)[j] != x,
        decreases len - i,
    {{
        if b[(off + i) as usize] == x {{
            proof {{ assert(span_view(b@, off, len)[i as int] == x); }}
            return true;
        }}
        i = i + 1;
    }}
    proof {{
        assert(!span_view(b@, off, len).contains(x));
    }}
    false
}}
"""
