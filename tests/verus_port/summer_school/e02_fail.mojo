# verus-test: summer_school.rs::e02_fail
# verus-expect: fail 1
def e02(p: Int):
    prove(implies(True, False))  # FAILS
