# verus-test: exec_termination.rs::exec_termination_flag_4
# verus-expect: reject
trait A:
    @staticmethod
    def b():
        ...


struct X(A):
    @staticmethod
    def b():
        while True:
            pass
