# verus-test: summer_school.rs::e01_fail
# verus-expect: fail 1
def e01():
    prove(5 < 3)  # FAILS
