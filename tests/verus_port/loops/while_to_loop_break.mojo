# verus-test: loops.rs::while_to_loop_break
# verus-expect: fail 1
@partial
def test(b: Bool):
    while b:
        break
    prove(not b)  # FAILS (while converted to loop due to break)
