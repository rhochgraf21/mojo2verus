# verus-test: when_used_as_spec.rs::allow_in_spec
# verus-expect: ok
# `#[verifier::allow_in_spec]` on a pure exec fn -> mojo2verus's automatic spec twin (any pure function is
# usable in specs); `returns !a` -> `@ensures(result == (not a))`.
# Partial: the generic `generic<T>` part (uninterpreted generic `arbitrary::<T>()` and a
# `loop decreases 0int { assume(false); }` diverging branch) is omitted.
@ensures(result == (not a))
def negate(a: Bool) -> Bool:
    return not a


@proof
def test(b: Bool):
    prove(negate(b) == (not b))
