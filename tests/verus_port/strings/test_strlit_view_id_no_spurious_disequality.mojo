# verus-test: strings.rs::test_strlit_view_id_no_spurious_disequality
# verus-expect: fail 1
@proof
def p():
    prove("hello" != "hello")  # FAILS
