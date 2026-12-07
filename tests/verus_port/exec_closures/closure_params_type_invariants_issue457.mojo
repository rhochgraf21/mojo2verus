# verus-test: exec_closures.rs::closure_params_type_invariants_issue457
# verus-expect: ok
def test(x: UInt8):
    prove(x < 256)

    def f(y: UInt8) {x}:
        prove(x < 256)
        prove(y < 256)
