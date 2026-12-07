# verus-test: modes.rs::if_spec_cond_proof
# verus-expect: ok
# `#[verifier::proof] fn` -> `@proof def`; the proof fn's local `a` is a ghost local;
# `a + 1` on the u64 ghost -> `UInt64(a + 1)` (proof-code arithmetic is unchecked).
@proof
def if_spec_cond_proof(i: UInt128) -> UInt64:
    var a: UInt64 = 2
    if i == 3:
        a = UInt64(a + 1)
    return a
