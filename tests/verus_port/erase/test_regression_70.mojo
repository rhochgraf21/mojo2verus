# verus-test: erase.rs::test_regression_70
# verus-expect: reject
# Rust's immutable `let v = 6; m(&mut v)` -> passing a read-only (immutable) argument `v` to a `mut`
# parameter (Mojo 1.2 has no immutable `let` locals; an immutable argument is the closest counterpart).
# Rejected by Mojo's compiler, as rustc rejects the original.
def m(mut v: UInt64):
    pass


def main_(v: UInt64):
    m(v)
