# verus-test: modes.rs::test_associated_proof_fn_call_pass
# verus-expect: ok
# `#[verifier::proof] struct Node { v: u32 }` -> a `@ghost` token struct; its methods are proof fns.
# `fn lemma(&self)` -> `def lemma(self)`; the (spec-mode) `other_node: Node` parameter becomes a read
# token parameter (Mojo has no spec-mode struct parameter); `assume_` -> `assume`.
@ghost
struct Node(Movable):
    var v: UInt32

    @requires(self.v < 10)
    @ensures(self.v * 2 < 20)
    def lemma(self):
        pass

    def other(self, other_node: Node):
        assume(other_node.v < 10)
        other_node.lemma()
