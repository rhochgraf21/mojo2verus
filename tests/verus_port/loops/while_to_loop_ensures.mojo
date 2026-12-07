# verus-test: loops.rs::while_to_loop_ensures
# verus-expect: fail 1
# Verus converts a `while` with `ensures` into a `loop`, losing `!b` after the loop; mojo2verus keeps
# the while loop (loop_ensures is an assertion after it), so `not b` is known: legitimate difference.
@partial
def test(b: Bool):
    while b:
        loop_ensures(True)
        pass
    prove(not b)  # FAILS (while converted to loop due to ensures)
